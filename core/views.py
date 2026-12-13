from django.contrib.auth import (
    authenticate,
    login,
    logout,
    get_user_model
)

from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction, IntegrityError
from .models import Funcionario

User = get_user_model()
from django.shortcuts import render, redirect, get_object_or_404
from .models import banco_de_dados, Produto, Categoria, Reserva, Imagem, Promocao
from .forms import banco_de_dadosForm, ReservaForm
from django.db.models import Prefetch, Q
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required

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
    return render (request, 'cont.html')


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
    return render (request, 'loc.html')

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
            Reserva, pk=reserva_id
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


#@login_required
def fotos_pratos(request):

    if request.method == 'POST':
        produto_id = request.POST.get('produto') or request.POST.get('produto_id')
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
    promocao = get_object_or_404(Promocao, pk=promocao_id)

    if request.method == 'POST':
        promocao.titulo = request.POST.get('titulo', promocao.titulo)
        promocao.descricao = request.POST.get('descricao', promocao.descricao)
        promocao.data_inicio = request.POST.get('data_inicio') or None
        promocao.data_fim = request.POST.get('data_fim') or None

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
    promocao = get_object_or_404(Promocao, pk=promocao_id)
    promocao.ativa = not promocao.ativa
    promocao.save(update_fields=['ativa'])
    return redirect('fcr_promocao')


@require_POST
def excluir_promocao(request, promocao_id):
    promocao = get_object_or_404(Promocao, pk=promocao_id)
    promocao.delete()
    return redirect('fcr_promocao')
