from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path
<<<<<<< HEAD
from core.views import listar_tabelas, cadastrar_bdd, pagina_inicial, pagina_contatos, cardapio, pagina_localizacao, pagina_funcionario, cardapio_teste, cadastrar_reserva, reserva_sucesso, promocoes, inicio_funcionario, reserva_funcionario, acao_reserva, fotos_pratos, fotos_clientes, pagina_fotos
=======
from core.views import (
    listar_tabelas, cadastrar_bdd, pagina_inicial, pagina_contatos,
    cardapio, pagina_localizacao, pagina_funcionario, cardapio_teste,
    cadastrar_reserva, reserva_sucesso, promocoes, inicio_funcionario,
    reserva_funcionario, acao_reserva, fotos_pratos, pagina_fotos,
    fcr_promocao, adicionar_promocao, editar_promocao,
    alternar_promocao, excluir_promocao
)
>>>>>>> 9f60938a08242b12033d33e01a8a69621551f394

urlpatterns = [ 
    path('reservas/', cadastrar_reserva, name='cadastrar_reserva'),
    path('reserva-sucesso/', reserva_sucesso, name='reserva_sucesso'),
    path('cardapio-teste/', cardapio_teste, name='cardapio_teste'),
    path('funcionario/', pagina_funcionario, name='pagina_funcionario'),
    path('contatos/', pagina_contatos, name='pagina_contatos'),
    path('', pagina_inicial, name='pagina_inicial'),   
    path('cardapio/', cardapio, name='cardapio'),
    path('banco_de_dados/', listar_tabelas, name='listar_tabelas'),
    path('cadastrar_bdd/', cadastrar_bdd, name='cadastrar_bdd'),
    path('localizacao/', pagina_localizacao, name='pagina_localizacao'),
    path('promocoes/', promocoes, name='promocoes'),
    path('pagina-func/', inicio_funcionario, name='inicio_funcionario'),
    path('funcionario/reservas/', reserva_funcionario, name='reserva_funcionario'),
    path('funcionario/reservas/<int:reserva_id>/acao/', acao_reserva, name='acao_reserva'),
    path('fotos-pratos/', fotos_pratos, name='fotos_pratos'),
<<<<<<< HEAD
    path('fotos/', pagina_fotos, name='pagina_fotos'),
    path('fotos_clientes/', fotos_clientes, name='fotos_clientes'),
=======
    path('fotos/', pagina_fotos, name='foto_cliente'),
    path('funcionario_promocao/', fcr_promocao, name='fcr_promocao'),
    path('funcionario_promocao/adicionar/', adicionar_promocao, name='adicionar_promocao'),
    path('funcionario_promocao/editar/<int:promocao_id>/', editar_promocao, name='editar_promocao'),
    path('funcionario_promocao/alternar/<int:promocao_id>/', alternar_promocao, name='alternar_promocao'),
    path('funcionario_promocao/excluir/<int:promocao_id>/', excluir_promocao, name='excluir_promocao'),
>>>>>>> 9f60938a08242b12033d33e01a8a69621551f394

    path('admin/', admin.site.urls),
]

if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )
