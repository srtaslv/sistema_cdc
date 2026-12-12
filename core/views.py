
from django.shortcuts import render, redirect, get_object_or_404
from .models import banco_de_dados, Produto, Categoria, Reserva, Imagem, Promocao
from .forms import banco_de_dadosForm, ReservaForm
from django.db.models import Prefetch, Q
from django.views.decorators.http import require_POST, require_http_methods
from django.contrib.auth.decorators import login_required
from django.contrib.admin.views.decorators import staff_member_required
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
        return redirect('inicio_funcionario')

    return render(request, 'funcionario.html')

def add_e_ret_funcionario(request):
    return render(request, 'add_e_ret_funcionario.html')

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
    return render(request, 'promocoes.html')


def inicio_funcionario(request):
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
