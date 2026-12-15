from django.shortcuts import render, redirect, get_object_or_404
from .models import banco_de_dados, Produto, Categoria, Reserva, Imagem, Promocao, Funcionario
from .forms import banco_de_dadosForm, ReservaForm
from django.db.models import Prefetch, Q
from django.views.decorators.http import require_POST, require_http_methods
from django.contrib.auth.decorators import login_required
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import authenticate, login, get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction, IntegrityError
from django.contrib import messages
from django.urls import reverse
from django import forms


def listar_tabelas(request):
    bdd = banco_de_dados.objects.all()
    contexto = {
        'todos_bdd': bdd
    }
    return render(request, 'banco_de_dados.html', contexto)


def cadastrar_bdd(request):
    form = banco_de_dadosForm(request.POST or None)

    if form.is_valid():
        form.save()
        return redirect('listar_tabelas')

    contexto = {
        'form_bdd': form
    }

    return render(request, 'bdd_cadastrar.html', contexto)


def pagina_inicial(request):
    return render(request, 'index.html')


def pagina_contatos(request):
    return render(request, 'cont.html')


def cardapio(request):
    produtos = Produto.objects.select_related('categoria').all()

    contexto = {
        'produtos': produtos
    }

    return render(request, 'cardapio.html', contexto)


def pagina_fotos(request):
    return render(request, 'fotos_clientes.html')


def fotos_clientes(request):
    return render(request, 'fotos_clientes.html')


def pagina_localizacao(request):
    return render(request, 'loc.html')


def pagina_funcionario(request):

    if request.method == 'POST':

        username = request.POST.get('username')
        password = request.POST.get('password')

        usuario = authenticate(
            request,
            username=username,
            password=password
        )

        if usuario is not None and usuario.is_active:

            if (
                usuario.is_superuser
                or Funcionario.objects.filter(
                    usuario=usuario
                ).exists()
            ):
                login(request, usuario)

                return redirect('inicio_funcionario')

        messages.error(
            request,
            'Usuário ou senha inválidos.'
        )

    return render(request, 'funcionario.html')

def esqueci_senha(request):
    return render(request, 'esqueci_senha.html')


# PERMISSÕES DE GERENCIAMENTO DE FUNCIONÁRIOS

def pode_gerenciar_funcionario(usuario, funcionario):

    if not usuario.is_authenticated or not usuario.is_active:
        return False

    # IMPEDIR O GERENCIAMENTO DA PRÓPRIA CONTA

    if usuario.pk == funcionario.usuario_id:
        return False

    # PROTEGER CONTAS DE SUPERUSUÁRIOS

    if funcionario.usuario.is_superuser:
        return False

    # PERMISSÕES DO ADMINISTRADOR

    if usuario.is_superuser:
        return True

    # PROTEGER GERENTES E USUÁRIOS ADMINISTRATIVOS

    if funcionario.cargo == 'gerente' or funcionario.usuario.is_staff:
        return False

    # PERMISSÕES DO GERENTE

    return Funcionario.objects.filter(
        usuario=usuario,
        cargo='gerente'
    ).exists()

@login_required(login_url='pagina_funcionario')
def add_e_ret_funcionario(request):

    usuario = request.user

    # VERIFICAR PERMISSÕES

    tem_permissao = usuario.is_active and (
        usuario.is_superuser
        or Funcionario.objects.filter(
            usuario=usuario,
            cargo='gerente'
        ).exists()
    )

    if not tem_permissao:
        messages.error(
            request,
            'Você não tem permissão para gerenciar funcionários.'
        )
        return redirect('inicio_funcionario')

    # MODELO DE USUÁRIOS DO DJANGO

    User = get_user_model()

    # CADASTRAR FUNCIONÁRIO

    if (
        request.method == 'POST'
        and request.POST.get('acao') == 'adicionar'
    ):

        nome = request.POST.get('nome', '').strip()
        username = request.POST.get('usuario', '').strip()
        cargo = request.POST.get('cargo', '')
        senha = request.POST.get('senha', '')
        confirmar_senha = request.POST.get('confirmar_senha', '')
        ativo = request.POST.get('ativo') == 'on'

        erros = []

        # VERIFICAR CAMPOS OBRIGATÓRIOS

        if not nome or not username or not cargo or not senha or not confirmar_senha:
            erros.append(
                'Preencha todos os campos obrigatórios.'
            )

        # VERIFICAR CARGOS PERMITIDOS

        cargos_permitidos = [
            'atendente',
            'cozinheiro',
            'outro'
        ]

        if usuario.is_superuser:
            cargos_permitidos.append('gerente')

        if cargo not in cargos_permitidos:
            erros.append(
                'Você não tem permissão para cadastrar esse cargo.'
            )

        # VERIFICAR USUÁRIO DUPLICADO

        if User.objects.filter(
            username__iexact=username
        ).exists():

            erros.append(
                'Esse nome de usuário já está cadastrado.'
            )

        # VERIFICAR CONFIRMAÇÃO DA SENHA

        if senha != confirmar_senha:
            erros.append(
                'As senhas informadas não são iguais.'
            )

        # SEPARAR NOME E SOBRENOME

        partes_nome = nome.split(maxsplit=1)

        primeiro_nome = partes_nome[0] if partes_nome else ''

        sobrenome = (
            partes_nome[1]
            if len(partes_nome) > 1
            else ''
        )

        # PREPARAR NOVO USUÁRIO

        novo_usuario = User(
            username=username,
            first_name=primeiro_nome,
            last_name=sobrenome,
            is_active=ativo,
            is_staff=False,
            is_superuser=False
        )

        # VALIDAR DADOS DO USUÁRIO

        try:
            novo_usuario.full_clean(
                exclude=['password'],
                validate_unique=False

            )

        except ValidationError as erro:
            erros.extend(erro.messages)

        # VALIDAR SEGURANÇA DA SENHA

        if senha:
            try:
                validate_password(
                    senha,
                    user=novo_usuario
                )

            except ValidationError as erro:
                erros.extend(erro.messages)

        # EXIBIR ERROS

        if erros:

            for erro in erros:
                messages.error(request, erro)

            return redirect(
                reverse('add_e_ret_funcionario')
                + '#modal-cadastro'
            )

        # SALVAR NO BANCO DE DADOS

        try:

            with transaction.atomic():

                novo_usuario.set_password(senha)

                novo_usuario.save()

                Funcionario.objects.create(
                    usuario=novo_usuario,
                    cargo=cargo
                )

        except IntegrityError:

            messages.error(
                request,
                'Não foi possível cadastrar o funcionário. '
                'Verifique se o usuário já existe.'
            )

            return redirect(
                reverse('add_e_ret_funcionario')
                + '#modal-cadastro'
            )

        # CADASTRO REALIZADO COM SUCESSO

        messages.success(
            request,
            'Funcionário cadastrado com sucesso!'
        )

        return redirect('add_e_ret_funcionario')


    # EDITAR DADOS DO FUNCIONÁRIO

    if (
        request.method == 'POST'
        and request.POST.get('acao') == 'editar'
    ):

        funcionario_id = request.POST.get('funcionario_id')

        try:
            funcionario_id = int(funcionario_id)

            if funcionario_id <= 0:
                return redirect('add_e_ret_funcionario')

        except (ValueError, TypeError):
            return redirect('add_e_ret_funcionario')

        funcionario = get_object_or_404(
            Funcionario.objects.select_related('usuario'),
            pk=funcionario_id
        )

        # VERIFICAR PERMISSÕES

        if not pode_gerenciar_funcionario(usuario, funcionario):

            messages.error(
                request,
                'Você não tem permissão para editar esse funcionário.',
                extra_tags='gerenciamento'
            )

            return redirect('add_e_ret_funcionario')

        # RECEBER OS DADOS DO FORMULÁRIO

        nome = request.POST.get('nome', '').strip()
        username = request.POST.get('usuario', '').strip()
        cargo = request.POST.get('cargo', '')
        ativo = request.POST.get('ativo') == 'on'

        erros = []

        # VALIDAR CAMPOS OBRIGATÓRIOS

        if not nome or not username or not cargo:

            erros.append(
                'Preencha todos os campos obrigatórios.'
            )

        # VALIDAR CARGOS PERMITIDOS

        cargos_permitidos = [
            'atendente',
            'cozinheiro',
            'outro'
        ]

        if usuario.is_superuser:
            cargos_permitidos.append('gerente')

        if cargo not in cargos_permitidos:

            erros.append(
                'Você não tem permissão para atribuir esse cargo.'
            )

        # VERIFICAR USUÁRIO DUPLICADO

        if User.objects.filter(
            username__iexact=username
        ).exclude(
            pk=funcionario.usuario_id
        ).exists():

            erros.append(
                'Esse nome de usuário já está cadastrado.'
            )

        # SEPARAR NOME E SOBRENOME

        partes_nome = nome.split(maxsplit=1)

        usuario_editado = funcionario.usuario

        usuario_editado.first_name = (
            partes_nome[0] if partes_nome else ''
        )

        usuario_editado.last_name = (
            partes_nome[1]
            if len(partes_nome) > 1
            else ''
        )

        usuario_editado.username = username
        usuario_editado.is_active = ativo

        # VALIDAR OS DADOS

        try:

            usuario_editado.full_clean(
                exclude=['password'],
                validate_unique=False
            )

        except ValidationError as erro:

            erros.extend(erro.messages)

        # ENDEREÇO DO FUNCIONÁRIO SELECIONADO

        endereco_edicao = (
            reverse('add_e_ret_funcionario')
            + f'?funcionario={funcionario.pk}'
        )

        # EXIBIR ERROS

        if erros:

            for erro in erros:

                messages.error(
                    request,
                    erro,
                    extra_tags='gerenciamento'
                )

            return redirect(endereco_edicao)

        # SALVAR ALTERAÇÕES

        try:

            with transaction.atomic():

                usuario_editado.save(
                    update_fields=[
                        'first_name',
                        'last_name',
                        'username',
                        'is_active'
                    ]
                )

                funcionario.cargo = cargo

                funcionario.save(
                    update_fields=['cargo']
                )

        except IntegrityError:

            messages.error(
                request,
                'Não foi possível salvar as alterações.',
                extra_tags='gerenciamento'
            )

            return redirect(endereco_edicao)

        # ALTERAÇÕES REALIZADAS COM SUCESSO

        messages.success(
            request,
            'Dados do funcionário atualizados com sucesso!'
        )

        return redirect(endereco_edicao)


    # ALTERAR SENHA DO FUNCIONÁRIO

    if (
        request.method == 'POST'
        and request.POST.get('acao') == 'alterar_senha'
    ):

        funcionario_id = request.POST.get('funcionario_id')

        try:
            funcionario_id = int(funcionario_id)

            if funcionario_id <= 0:
                return redirect('add_e_ret_funcionario')

        except (ValueError, TypeError):
            return redirect('add_e_ret_funcionario')

        funcionario = get_object_or_404(
            Funcionario.objects.select_related('usuario'),
            pk=funcionario_id
        )

        # VERIFICAR PERMISSÕES

        if not pode_gerenciar_funcionario(usuario, funcionario):

            messages.error(
                request,
                'Você não tem permissão para alterar a senha desse funcionário.',
                extra_tags='gerenciamento'
            )

            return redirect('add_e_ret_funcionario')

        # RECEBER AS SENHAS DO FORMULÁRIO

        senha = request.POST.get('senha', '')
        confirmar_senha = request.POST.get('confirmar_senha', '')

        erros = []

        endereco_edicao = (
            reverse('add_e_ret_funcionario')
            + f'?funcionario={funcionario.pk}'
        )

        # VERIFICAR CAMPOS OBRIGATÓRIOS

        if not senha or not confirmar_senha:

            erros.append(
                'Preencha os dois campos de senha.'
            )

        # VERIFICAR SE AS SENHAS SÃO IGUAIS

        elif senha != confirmar_senha:

            erros.append(
                'As senhas informadas não são iguais.'
            )

        else:

            # VALIDAR SEGURANÇA DA NOVA SENHA

            try:

                validate_password(
                    senha,
                    user=funcionario.usuario
                )

            except ValidationError as erro:

                erros.extend(erro.messages)

            # IMPEDIR A REUTILIZAÇÃO DA SENHA ATUAL

            if funcionario.usuario.check_password(senha):

                erros.append(
                    'A nova senha deve ser diferente da senha atual.'
                )

        # EXIBIR MENSAGENS DE ERRO

        if erros:

            for erro in erros:

                messages.error(
                    request,
                    erro,
                    extra_tags='gerenciamento'
                )

            return redirect(endereco_edicao)

        # SALVAR A NOVA SENHA COM SEGURANÇA

        funcionario.usuario.set_password(senha)

        funcionario.usuario.save(
            update_fields=['password']
        )

        # ALTERAÇÃO REALIZADA COM SUCESSO

        messages.success(
            request,
            'Senha do funcionário alterada com sucesso!'
        )

        return redirect(endereco_edicao)


    # REMOVER FUNCIONÁRIO

    if (
        request.method == 'POST'
        and request.POST.get('acao') == 'remover'
    ):

        funcionario_id = request.POST.get('funcionario_id')

        try:

            funcionario_id = int(funcionario_id)

            if not 0 < funcionario_id <= 9223372036854775807:
                return redirect('add_e_ret_funcionario')

        except (ValueError, TypeError):

            return redirect('add_e_ret_funcionario')

        funcionario = get_object_or_404(
            Funcionario.objects.select_related('usuario'),
            pk=funcionario_id
        )

        # VERIFICAR PERMISSÕES

        if not pode_gerenciar_funcionario(usuario, funcionario):

            messages.error(
                request,
                'Você não tem permissão para remover esse funcionário.',
                extra_tags='gerenciamento'
            )

            return redirect('add_e_ret_funcionario')

        # VERIFICAR CONFIRMAÇÃO DA REMOÇÃO

        if request.POST.get('confirmar_remocao') != 'sim':

            messages.error(
                request,
                'É necessário confirmar a remoção do funcionário.',
                extra_tags='gerenciamento'
            )

            return redirect(
                reverse('add_e_ret_funcionario')
                + f'?funcionario={funcionario.pk}'
            )

        # GUARDAR O NOME DO FUNCIONÁRIO

        nome_funcionario = (
            funcionario.usuario.get_full_name()
            or funcionario.usuario.username
        )

        # REMOVER A CONTA DO USUÁRIO

        try:

            with transaction.atomic():

                funcionario.usuario.delete()

        except IntegrityError:

            messages.error(
                request,
                'Não foi possível remover o funcionário devido a registros relacionados.',
                extra_tags='gerenciamento'
            )

            return redirect('add_e_ret_funcionario')

        # REMOÇÃO REALIZADA COM SUCESSO

        messages.success(
            request,
            f'O funcionário "{nome_funcionario}" foi removido com sucesso!'
        )

        return redirect('add_e_ret_funcionario')


    # SELECIONAR FUNCIONÁRIO PARA EDIÇÃO

    funcionario_id = request.GET.get('funcionario')

    funcionario_selecionado = None

    if funcionario_id:

        try:
            funcionario_id = int(funcionario_id)

            if funcionario_id <= 0:
                return redirect('add_e_ret_funcionario')

        except (ValueError, TypeError):
            return redirect('add_e_ret_funcionario')

        funcionario_selecionado = get_object_or_404(
            Funcionario.objects.select_related('usuario'),
            pk=funcionario_id
        )

        if not pode_gerenciar_funcionario(
            usuario,
            funcionario_selecionado
        ):

            messages.error(
                request,
                'Você não tem permissão para gerenciar esse funcionário.',
                extra_tags='gerenciamento'
            )

            return redirect('add_e_ret_funcionario')

    # LISTAR FUNCIONÁRIOS CADASTRADOS

    funcionarios = Funcionario.objects.select_related(
        'usuario'
    ).order_by(
        'usuario__first_name',
        'usuario__last_name',
        'usuario__username'
    )

     # VERIFICAR PERMISSÕES DOS BOTÕES DE AÇÕES

    for funcionario in funcionarios:

        funcionario.pode_gerenciar = pode_gerenciar_funcionario(
            usuario,
            funcionario
        )
    contexto = {
        'funcionarios': funcionarios,
        'funcionario_selecionado': funcionario_selecionado,
    }

    return render(
        request,
        'add_e_ret_funcionario.html',
        contexto
    )


def cardapio_teste(request):
    categorias = Categoria.objects.filter(
        produtos__disponivel=True
    ).distinct().prefetch_related(
        Prefetch(
            'produtos',
            queryset=Produto.objects.filter(disponivel=True)
        )
    )

    return render(request, 'cardapio_teste.html', {
        'categorias': categorias
    })


def cadastrar_reserva(request):
    if request.method == 'POST':
        form = ReservaForm(request.POST)

        if form.is_valid():
            form.save()
            return redirect('reserva_sucesso')
    else:
        form = ReservaForm()

    return render(request, 'reserva.html', {
        'form': form
    })


def reserva_sucesso(request):
    return render(request, 'reserva_sucesso.html')


def promocoes(request):
    promocoes = Promocao.objects.filter(ativa=True)

    return render(request, 'promocoes.html', {
        'promocoes': promocoes
    })


@login_required(login_url='pagina_funcionario')
def inicio_funcionario(request):

    if not request.user.is_active or not (
        request.user.is_superuser
        or Funcionario.objects.filter(
            usuario=request.user
        ).exists()
    ):
        return redirect('pagina_funcionario')

    return render(request, 'inicio_funcionario.html')


# GERENCIAMENTO DE RESERVAS

def reserva_funcionario(request):
    reservas = Reserva.objects.all().order_by(
        'data_reserva', 'horario'
    )

    busca = request.GET.get('busca', '').strip()

    if busca:
        reservas = reservas.filter(
            Q(nome_reserva__icontains=busca) |
            Q(email__icontains=busca)
        )

    filtro = request.GET.get('status', 'todas')

    if filtro == 'pendentes':
        reservas = reservas.filter(status='pendente')

    elif filtro == 'aprovadas':
        reservas = reservas.filter(status='confirmada')

    elif filtro == 'rejeitadas':
        reservas = reservas.filter(status='rejeitada')

    elif filtro == 'canceladas':
        reservas = reservas.filter(status='cancelada')

    contagens = {
        'todas': Reserva.objects.count(),
        'pendentes': Reserva.objects.filter(status='pendente').count(),
        'aprovadas': Reserva.objects.filter(status='confirmada').count(),
        'rejeitadas': Reserva.objects.filter(status='rejeitada').count(),
        'canceladas': Reserva.objects.filter(status='cancelada').count(),
    }

    reserva_id = request.GET.get('reserva')
    reserva_selecionada = None

    if reserva_id:
        reserva_selecionada = get_object_or_404(
            Reserva,
            pk=reserva_id
        )

    contexto = {
        'reservas': reservas,
        'busca': busca,
        'filtro': filtro,
        'contagens': contagens,
        'reserva_selecionada': reserva_selecionada,
    }

    return render(
        request,
        'reserva_funcionario.html',
        contexto
    )


@require_POST
def acao_reserva(request, reserva_id):
    reserva = get_object_or_404(Reserva, pk=reserva_id)
    acao = request.POST.get('acao')

    if acao == 'aprovar':
        reserva.status = 'confirmada'

    elif acao == 'rejeitar':
        reserva.status = 'rejeitada'

    elif acao == 'cancelar':
        reserva.status = 'cancelada'

    else:
        return redirect('reserva_funcionario')

    reserva.save(update_fields=['status'])

    return redirect(
        f'/funcionario/reservas/?reserva={reserva.pk}'
    )


# GERENCIAMENTO DE FOTOS

# @login_required
def fotos_pratos(request):

    if request.method == 'POST':

        produto_id = (
            request.POST.get('produto') or
            request.POST.get('produto_id')
        )

        descricao = request.POST.get('descricao')
        fotos = request.FILES.getlist('fotos')

        if produto_id:

            produto = get_object_or_404(
                Produto,
                id=produto_id
            )

            if descricao is not None:
                produto.detalhes = descricao
                produto.save()

            for foto in fotos:
                Imagem.objects.create(
                    produto=produto,
                    arquivo=foto,
                    descricao_imagem=produto.descricao
                )

            return redirect('fotos_pratos')

    produtos = Produto.objects.select_related(
        'categoria'
    ).prefetch_related('imagens').all()

    categorias = Categoria.objects.all()

    contexto = {
        'produtos': produtos,
        'categorias': categorias
    }

    return render(
        request,
        'fotos_pratos.html',
        contexto
    )


# GERENCIAMENTO DE PROMOÇÕES

def fcr_promocao(request):
    lista = Promocao.objects.all().order_by('-id')

    contexto = {
        'promocoes': lista,
        'total_promocoes': lista.count(),
        'total_ativas': lista.filter(ativa=True).count(),
        'total_ocultas': lista.filter(ativa=False).count(),
        'promocao_edicao': None,
    }

    return render(request, 'fcr_promocao.html', contexto)


@require_POST
def adicionar_promocao(request):

    titulo = request.POST.get('titulo', '')
    descricao = request.POST.get('descricao', '')
    data_inicio = request.POST.get('data_inicio') or None
    data_fim = request.POST.get('data_fim') or None
    imagem = request.FILES.get('imagem')

    Promocao.objects.create(
        titulo=titulo,
        descricao=descricao,
        data_inicio=data_inicio,
        data_fim=data_fim,
        imagem=imagem,
        ativa=True
    )

    return redirect('fcr_promocao')


def editar_promocao(request, promocao_id):

    promocao = get_object_or_404(
        Promocao,
        pk=promocao_id
    )

    if request.method == 'POST':

        promocao.titulo = request.POST.get(
            'titulo',
            promocao.titulo
        )

        promocao.descricao = request.POST.get(
            'descricao',
            promocao.descricao
        )

        promocao.data_inicio = (
            request.POST.get('data_inicio') or None
        )

        promocao.data_fim = (
            request.POST.get('data_fim') or None
        )

        if request.FILES.get('imagem'):
            promocao.imagem = request.FILES.get('imagem')

        promocao.save()

        return redirect('fcr_promocao')

    lista = Promocao.objects.all().order_by('-id')

    contexto = {
        'promocoes': lista,
        'total_promocoes': lista.count(),
        'total_ativas': lista.filter(ativa=True).count(),
        'total_ocultas': lista.filter(ativa=False).count(),
        'promocao_edicao': promocao,
    }

    return render(request, 'fcr_promocao.html', contexto)


@require_POST
def alternar_promocao(request, promocao_id):

    promocao = get_object_or_404(
        Promocao,
        pk=promocao_id
    )

    promocao.ativa = not promocao.ativa
    promocao.save(update_fields=['ativa'])

    return redirect('fcr_promocao')


@require_POST
def excluir_promocao(request, promocao_id):

    promocao = get_object_or_404(
        Promocao,
        pk=promocao_id
    )

    promocao.delete()

    return redirect('fcr_promocao')


# GERENCIAMENTO DO CARDÁPIO

class ProdutoForm(forms.ModelForm):

    class Meta:
        model = Produto

        fields = [
            'categoria',
            'descricao',
            'valor_produto',
            'preco_sob_consulta',
            'detalhes',
            'disponivel',
        ]

    def clean(self):

        dados = super().clean()

        preco = dados.get('valor_produto')
        sob_consulta = dados.get('preco_sob_consulta')

        if sob_consulta:
            dados['valor_produto'] = None

        elif preco is None:
            self.add_error(
                'valor_produto',
                'Informe o preço ou marque preço sob consulta.'
            )

        elif preco < 0:
            self.add_error(
                'valor_produto',
                'O preço não pode ser negativo.'
            )

        return dados


# CONTEXTO DO CARDÁPIO

def contexto_cardapio(
    request,
    produto_selecionado=None,
    novo_produto=False,
    confirmar_exclusao=False
):

    busca = request.GET.get('busca', '').strip()

    categoria_filtro = request.GET.get('categoria', '')

    try:
        categoria_filtro = int(categoria_filtro)

        if categoria_filtro <= 0:
            categoria_filtro = None

    except (ValueError, TypeError):
        categoria_filtro = None

    categorias = Categoria.objects.prefetch_related(
        'produtos'
    ).order_by('id')

    produtos_listagem = Produto.objects.all().order_by('id')

    if busca:

        produtos_listagem = produtos_listagem.filter(
            Q(descricao__icontains=busca) |
            Q(detalhes__icontains=busca)
        )

    categorias_listagem = Categoria.objects.all().order_by('id')

    if categoria_filtro:

        categorias_listagem = categorias_listagem.filter(
            id=categoria_filtro
        )

    if busca:

        categorias_listagem = categorias_listagem.filter(
            produtos__in=produtos_listagem
        ).distinct()

    categorias_listagem = categorias_listagem.prefetch_related(
        Prefetch(
            'produtos',
            queryset=produtos_listagem
        )
    )

    return {
        'categorias': categorias,
        'categorias_listagem': categorias_listagem,
        'total_produtos': Produto.objects.count(),
        'produto_selecionado': produto_selecionado,
        'novo_produto': novo_produto,
        'confirmar_exclusao': confirmar_exclusao,
        'busca': busca,
        'categoria_filtro': categoria_filtro,
    }


# TELA PRINCIPAL DO GERENCIAMENTO

@staff_member_required
def fcr_cardapio(request):

    produto_id = request.GET.get('produto')

    novo_produto = request.GET.get('novo') == '1'

    produto_selecionado = None

    if produto_id:

        try:
            produto_id = int(produto_id)
        except (ValueError, TypeError):
            return redirect('fcr_cardapio')

        produto_selecionado = get_object_or_404(
            Produto,
            pk=produto_id
        )

        novo_produto = False

    contexto = contexto_cardapio(
        request,
        produto_selecionado=produto_selecionado,
        novo_produto=novo_produto
    )

    return render(
        request,
        'fcr_cardapio.html',
        contexto
    )


# ADICIONAR PRODUTO

@staff_member_required
@require_POST
def adicionar_produto(request):

    form = ProdutoForm(request.POST)

    if form.is_valid():

        produto = form.save()

        messages.success(
            request,
            'Produto adicionado com sucesso!'
        )

        return redirect(
            f"{reverse('fcr_cardapio')}?produto={produto.id}"
        )

    for erros in form.errors.values():

        for erro in erros:

            messages.error(
                request,
                erro
            )

    return redirect(
        f"{reverse('fcr_cardapio')}?novo=1"
    )


# EDITAR PRODUTO

@staff_member_required
@require_POST
def editar_produto(request, produto_id):

    produto = get_object_or_404(
        Produto,
        pk=produto_id
    )

    form = ProdutoForm(
        request.POST,
        instance=produto
    )

    if form.is_valid():

        form.save()

        messages.success(
            request,
            'Alterações salvas com sucesso!'
        )

    else:

        for erros in form.errors.values():

            for erro in erros:

                messages.error(
                    request,
                    erro
                )

    return redirect(
        f"{reverse('fcr_cardapio')}?produto={produto.id}"
    )


# EXCLUIR PRODUTO

@staff_member_required
@require_http_methods(['GET', 'POST'])
def excluir_produto(request, produto_id):

    produto = get_object_or_404(
        Produto,
        pk=produto_id
    )

    if request.method == 'POST':

        nome_produto = produto.descricao

        produto.delete()

        messages.success(
            request,
            f'O produto "{nome_produto}" foi removido.'
        )

        return redirect('fcr_cardapio')

    contexto = contexto_cardapio(
        request,
        produto_selecionado=produto,
        confirmar_exclusao=True
    )

    return render(
        request,
        'fcr_cardapio.html',
        contexto
    )
