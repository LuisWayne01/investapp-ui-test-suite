import os
import random

import pytest
from playwright.sync_api import Page, expect
from pages.asset_manager_page import AssetManagerPage
from pages.navbar_component import NavbarComponent
from pages.login_modal_page import LoginModalPage
from pages.portfolio_page import PortfolioPage
from pages.yield_simulator_page import YieldSimulatorPage

UI_BASE_URL = os.getenv("UI_BASE_URL", "http://investapp-frontend.s3-website-us-east-1.amazonaws.com")
TEST_USER = os.getenv("TEST_USER", "userXX")
TEST_PASSWORD = os.getenv("TEST_PASSWORD", "password")


@pytest.fixture
def asset_manager_page(page: Page) -> AssetManagerPage:
    return AssetManagerPage(page)


@pytest.fixture(scope="session")
def base_url():
    return UI_BASE_URL


@pytest.fixture
def navbar(page: Page) -> NavbarComponent:
    return NavbarComponent(page)


@pytest.fixture
def login_modal(page: Page) -> LoginModalPage:
    return LoginModalPage(page)


@pytest.fixture
def portfolio_page(page: Page) -> PortfolioPage:
    return PortfolioPage(page)


@pytest.fixture
def logged_page(page: Page, base_url: str, navbar: NavbarComponent, login_modal: LoginModalPage) -> Page:
    """
    Fixture que entrega o navegador logado via POM.
    Abre o sistema, clica em Entrar na Navbar, executa o login e aguarda a sessão ativa.
    """
    page.goto(base_url)
    navbar.clicar_entrar()
    expect(login_modal.container_modal).to_be_visible()

    login_modal.realizar_login(TEST_USER, TEST_PASSWORD)
    if not navbar.aguardar_sessao_ativa():
        # pytrace=False: mensagem curta, sem o snapshot da tela (que mostraria a senha).
        pytest.fail("Login não concluído em 30 s (API lenta ou fora do ar).", pytrace=False)

    return page


@pytest.fixture
def carteira_com_aportes(logged_page: Page, navbar: NavbarComponent, portfolio_page: PortfolioPage):
    """Garante aportes na carteira (Simulador, Otimizador e Patrimônio dependem deles).

    Cria dois aportes com prazo único e os exclui ao final do teste, para a
    carteira compartilhada não acumular dados.
    """
    dias_inv = str(random.randint(1000, 1999))
    dias_plan = str(int(dias_inv) + 365)
    aportes = [("CDB", "10", "100.00"), ("Poupança", "20", "50.00")]

    navbar.navegar_para_carteira()
    portfolio_page.aguardar_carregamento()
    for ativo, quantidade, preco in aportes:
        portfolio_page.cadastrar_aporte(ativo, quantidade, preco, dias_inv, dias_plan)
        expect(portfolio_page.obter_linha_por_ativo_e_prazo(ativo, dias_inv, dias_plan)).to_be_visible(
            timeout=15000)

    yield aportes

    navbar.navegar_para_carteira()
    portfolio_page.aguardar_carregamento()
    for ativo, _, _ in aportes:
        portfolio_page.excluir_todas_as_linhas(
            portfolio_page.obter_linhas_por_ativo_e_prazo(ativo, dias_inv, dias_plan))


@pytest.fixture
def yield_page(page: Page) -> YieldSimulatorPage:
    return YieldSimulatorPage(page)


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """Captura a tela ao final de cada teste e anexa ao relatório HTML (pytest-html)."""
    outcome = yield
    report = outcome.get_result()
    extras = getattr(report, "extras", [])

    if report.when == "call":
        page = item.funcargs.get("page")
        if page:
            screenshot_dir = os.path.join("reports", "screenshots")
            os.makedirs(screenshot_dir, exist_ok=True)
            screenshot_path = os.path.join(screenshot_dir, f"{item.name}.png")
            page.screenshot(path=screenshot_path, full_page=True)

            pytest_html_plugin = item.config.pluginmanager.getplugin("html")
            if pytest_html_plugin:
                extras.append(pytest_html_plugin.extras.image(os.path.abspath(screenshot_path)))
        report.extras = extras
