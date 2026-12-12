from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path

from core.views import (
    listar_tabelas,
    cadastrar_bdd,
    pagina_inicial,
    pagina_contatos,
    cardapio,
    pagina_localizacao,
    pagina_funcionario,
    cardapio_teste,
    cadastrar_reserva,
    reserva_sucesso,
    promocoes,
    inicio_funcionario,
    reserva_funcionario,
    acao_reserva,
    fotos_pratos,
    fotos_clientes,
    pagina_fotos,
    fcr_promocao,
    adicionar_promocao,
    editar_promocao,
    alternar_promocao,
    excluir_promocao,
    fcr_cardapio,
    adicionar_produto,
    editar_produto,
    excluir_produto,
    add_e_ret_funcionario,
)


urlpatterns = [

    # PÁGINAS DOS CLIENTES

    path('', pagina_inicial, name='pagina_inicial'),

    path('contatos/', pagina_contatos, name='pagina_contatos'),

    path('cardapio/', cardapio, name='cardapio'),

    path('cardapio-teste/', cardapio_teste, name='cardapio_teste'),

    path('localizacao/', pagina_localizacao, name='pagina_localizacao'),

    path('promocoes/', promocoes, name='promocoes'),

    path('fotos/', pagina_fotos, name='fotos_clientes'),


    # RESERVAS DOS CLIENTES

    path('reservas/', cadastrar_reserva, name='cadastrar_reserva'),

    path('reserva-sucesso/', reserva_sucesso, name='reserva_sucesso'),


    # BANCO DE DADOS

    path('banco_de_dados/', listar_tabelas, name='listar_tabelas'),

    path('cadastrar_bdd/', cadastrar_bdd, name='cadastrar_bdd'),


    # PAINEL DO FUNCIONÁRIO

    path('funcionario/', pagina_funcionario, name='pagina_funcionario'),

    path('pagina-func/', inicio_funcionario, name='inicio_funcionario'),


    # GERENCIAMENTO DE FUNCIONÁRIOS

    path(
        'funcionario/gerenciar/',
        add_e_ret_funcionario,
        name='add_e_ret_funcionario'
    ),


    # GERENCIAMENTO DE RESERVAS

    path(
        'funcionario/reservas/',
        reserva_funcionario,
        name='reserva_funcionario'
    ),

    path(
        'funcionario/reservas/<int:reserva_id>/acao/',
        acao_reserva,
        name='acao_reserva'
    ),


    # GERENCIAMENTO DE FOTOS

    path('fotos-pratos/', fotos_pratos, name='fotos_pratos'),


    # GERENCIAMENTO DE PROMOÇÕES

    path(
        'funcionario_promocao/',
        fcr_promocao,
        name='fcr_promocao'
    ),

    path(
        'funcionario_promocao/adicionar/',
        adicionar_promocao,
        name='adicionar_promocao'
    ),

    path(
        'funcionario_promocao/editar/<int:promocao_id>/',
        editar_promocao,
        name='editar_promocao'
    ),

    path(
        'funcionario_promocao/alternar/<int:promocao_id>/',
        alternar_promocao,
        name='alternar_promocao'
    ),

    path(
        'funcionario_promocao/excluir/<int:promocao_id>/',
        excluir_promocao,
        name='excluir_promocao'
    ),


    # GERENCIAMENTO DO CARDÁPIO

    path(
        'funcionario_cardapio/',
        fcr_cardapio,
        name='fcr_cardapio'
    ),

    path(
        'funcionario_cardapio/adicionar/',
        adicionar_produto,
        name='adicionar_produto'
    ),

    path(
        'funcionario_cardapio/editar/<int:produto_id>/',
        editar_produto,
        name='editar_produto'
    ),

    path(
        'funcionario_cardapio/excluir/<int:produto_id>/',
        excluir_produto,
        name='excluir_produto'
    ),


    # ADMINISTRAÇÃO

    path('admin/', admin.site.urls),

]


if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )
