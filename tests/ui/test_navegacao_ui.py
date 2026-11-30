"""Integrante 9 — Ana Júlia: navegação entre abas e logout (InvestApp).

Regra de ouro: este arquivo não tem seletores nem cliques diretos. Tudo passa
pelos Page Objects existentes (NavbarComponent, LoginModalPage, PortfolioPage)
e o teste só faz expect(...).

Local no projeto: tests/ui/test_navegacao_ui.py
"""
import os

from playwright.sync_api import Page, expect

from pages.login_modal_page import LoginModalPage
from pages.navbar_component import NavbarComponent
from pages.portfolio_page import PortfolioPage

TEST_USER = os.getenv("TEST_USER", "userXX")
TEST_PASSWORD = os.getenv("TEST_PASSWORD", "password")


def test_navbar_exibe_todas_as_abas_apos_login(logged_page: Page, navbar: NavbarComponent):
    """Com a sessão ativa, todos os links de aba e o botão Sair ficam visíveis."""
    expect(navbar.link_carteira).to_be_visible()
    expect(navbar.link_simulador_rendimento).to_be_visible()
    expect(navbar.link_otimizador_fiscal).to_be_visible()
    expect(navbar.link_gerenciar_taxas).to_be_visible()
    expect(navbar.botao_sair).to_be_visible()
    expect(navbar.botao_entrar).not_to_be_visible()


def test_navegar_para_carteira_exibe_formulario(
    logged_page: Page, navbar: NavbarComponent, portfolio_page: PortfolioPage
):
    """A aba Carteira renderiza o formulário de aportes."""
    navbar.navegar_para_carteira()
    expect(portfolio_page.botao_adicionar).to_be_visible(timeout=10000)
    expect(portfolio_page.select_ativo).to_be_visible()


def test_sair_da_carteira_para_simulador_oculta_formulario(
    logged_page: Page, navbar: NavbarComponent, portfolio_page: PortfolioPage
):
    """Ao trocar de aba, o conteúdo da Carteira deixa de ser exibido."""
    navbar.navegar_para_carteira()
    expect(portfolio_page.botao_adicionar).to_be_visible(timeout=10000)

    navbar.navegar_para_simulador()
    expect(portfolio_page.botao_adicionar).not_to_be_visible()


def test_sair_da_carteira_para_otimizador_fiscal_oculta_formulario(
    logged_page: Page, navbar: NavbarComponent, portfolio_page: PortfolioPage
):
    navbar.navegar_para_carteira()
    expect(portfolio_page.botao_adicionar).to_be_visible(timeout=10000)

    navbar.navegar_para_otimizador_fiscal()
    expect(portfolio_page.botao_adicionar).not_to_be_visible()


def test_sair_da_carteira_para_gerenciar_taxas_oculta_formulario(
    logged_page: Page, navbar: NavbarComponent, portfolio_page: PortfolioPage
):
    navbar.navegar_para_carteira()
    expect(portfolio_page.botao_adicionar).to_be_visible(timeout=10000)

    navbar.navegar_para_gerenciar_taxas()
    expect(portfolio_page.botao_adicionar).not_to_be_visible()


def test_voltar_para_carteira_apos_percorrer_todas_as_abas(
    logged_page: Page, navbar: NavbarComponent, portfolio_page: PortfolioPage
):
    """Percorre todas as abas e volta para a Carteira; a sessão deve continuar ativa."""
    navbar.navegar_para_simulador()
    navbar.navegar_para_otimizador_fiscal()
    navbar.navegar_para_gerenciar_taxas()
    navbar.navegar_para_carteira()

    expect(portfolio_page.botao_adicionar).to_be_visible(timeout=10000)
    expect(navbar.botao_sair).to_be_visible()


def test_logout_retorna_ao_estado_deslogado(logged_page: Page, navbar: NavbarComponent):
    """Clicar em Sair encerra a sessão e volta a exibir o botão Entrar."""
    navbar.clicar_sair()

    expect(navbar.botao_entrar).to_be_visible(timeout=10000)
    expect(navbar.botao_sair).not_to_be_visible()


def test_logout_oculta_conteudo_da_carteira(
    logged_page: Page, navbar: NavbarComponent, portfolio_page: PortfolioPage
):
    """Depois do logout, o formulário de aportes não pode ficar acessível."""
    navbar.navegar_para_carteira()
    expect(portfolio_page.botao_adicionar).to_be_visible(timeout=10000)

    navbar.clicar_sair()

    expect(navbar.botao_entrar).to_be_visible(timeout=10000)
    expect(portfolio_page.botao_adicionar).not_to_be_visible()


def test_login_novamente_apos_logout(
    logged_page: Page, navbar: NavbarComponent, login_modal: LoginModalPage
):
    """Ciclo completo: logout seguido de novo login com as mesmas credenciais."""
    navbar.clicar_sair()
    expect(navbar.botao_entrar).to_be_visible(timeout=10000)

    navbar.clicar_entrar()
    expect(login_modal.container_modal).to_be_visible()
    login_modal.realizar_login(TEST_USER, TEST_PASSWORD)

    expect(navbar.botao_sair).to_be_visible(timeout=30000)
    expect(navbar.link_carteira).to_be_visible()
