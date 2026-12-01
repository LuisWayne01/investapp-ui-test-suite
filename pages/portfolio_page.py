from playwright.sync_api import Page, Locator

from pages.base_page import BasePage


def converter_moeda_para_float(texto: str) -> float:
    """Converte um texto como 'R$ 1.234,56' para 1234.56."""
    limpo = (
        texto.replace("R$", "")
        .replace("\xa0", "")
        .replace(" ", "")
        .replace(".", "")
        .replace(",", ".")
    )
    return float(limpo) if limpo else 0.0


class PortfolioPage(BasePage):
    """Representa a aba da Carteira de Investimentos (Portfolio.jsx) — US02.

    Integrante 3: cadastro de aportes e validação da inserção na tabela.
    Integrante 4: exclusão de ativos, alertas de confirmação e Patrimônio Total.
    """

    def __init__(self, page: Page):
        super().__init__(page)
        self.secao_carteira = page.locator("[data-testid='section-portfolio']")

        # Formulário de Cadastro
        self.select_ativo = page.locator("[data-testid='select-asset-name']")
        self.input_quantidade = page.locator("[data-testid='input-asset-amount']")
        self.input_preco_compra = page.locator("[data-testid='input-asset-price']")
        self.input_dias_investidos = page.locator("[data-testid='input-asset-days-invested']")
        self.input_dias_planejados = page.locator("[data-testid='input-asset-planned-days']")
        self.botao_adicionar = page.locator("[data-testid='btn-add-asset']")

        # Indicadores e Tabela
        self.card_patrimonio_total = page.locator("[data-testid='summary-current-val']")
        self.card_projecao_futura = page.locator("[data-testid='summary-future-val']")
        self.linhas_tabela_carteira = page.locator("[data-testid='table-portfolio'] tbody tr")
        self.linhas_de_ativos = page.locator("[data-testid^='portfolio-row-']")
        self.alerta_erro = page.locator("[data-testid='portfolio-error']")

        # [Integrante 4] Alertas nativos (alert/confirm) são aceitos e registrados.
        self.mensagens_dialogo = []
        page.on("dialog", self._aceitar_dialogo)

        # Enquanto GET /api/investments não responde, a tabela mostra
        # "Nenhum ativo cadastrado..." mesmo com a carteira cheia.
        # A lista é buscada de novo a cada vez que a aba Carteira é aberta.
        self._lista_carregada = False
        self._buscas_pendentes = 0
        page.on("request", self._registrar_busca)
        page.on("requestfinished", self._registrar_fim_da_busca)
        page.on("requestfailed", self._registrar_fim_da_busca)

    @staticmethod
    def _e_busca_da_lista(request) -> bool:
        return request.method == "GET" and request.url.split("?")[0].endswith("/api/investments")

    def _registrar_busca(self, request):
        if self._e_busca_da_lista(request):
            self._buscas_pendentes += 1
            self._lista_carregada = False

    def _registrar_fim_da_busca(self, request):
        if self._e_busca_da_lista(request):
            self._buscas_pendentes = max(0, self._buscas_pendentes - 1)
            if self._buscas_pendentes == 0:
                self._lista_carregada = True

    # ================= Integrante 3 — Cadastro de aportes =================
    def aguardar_carregamento(self, timeout_ms: int = 30000):
        """Espera a aba Carteira aparecer e a lista de investimentos chegar da API."""
        self.secao_carteira.wait_for(state="visible")
        self.page.wait_for_timeout(300)  # dá tempo de a aba disparar a nova busca
        esperado = 0
        while not self._lista_carregada and esperado < timeout_ms:
            self.page.wait_for_timeout(250)
            esperado += 250
        self.linhas_tabela_carteira.first.wait_for(state="visible")
        self.page.wait_for_load_state("networkidle")

    def selecionar_ativo(self, ativo: str):
        self.select_ativo.wait_for(state="visible")
        try:
            self.select_ativo.select_option(value=ativo, timeout=5000)
        except Exception:
            self.select_ativo.select_option(label=ativo)

    def preencher_formulario(self, ativo: str, quantidade: str, preco: str, dias_inv: str, dias_plan: str):
        """Preenche os cinco campos do formulário sem submeter."""
        self.selecionar_ativo(ativo)
        self.input_quantidade.fill(quantidade)
        self.input_preco_compra.fill(preco)
        self.input_dias_investidos.fill(dias_inv)
        self.input_dias_planejados.fill(dias_plan)

    def submeter_formulario(self):
        self.botao_adicionar.click()

    def cadastrar_aporte(self, ativo: str, quantidade: str, preco: str, dias_inv: str, dias_plan: str):
        """Preenche todos os campos do formulário e submete o novo aporte."""
        self.preencher_formulario(ativo, quantidade, preco, dias_inv, dias_plan)
        self.submeter_formulario()

    def obter_linha_por_ativo(self, nome_ativo: str) -> Locator:
        """Retorna a última linha da tabela que contém o ativo informado."""
        return self.linhas_de_ativos.filter(has_text=nome_ativo).last

    def obter_linha_por_ativo_e_prazo(self, nome_ativo: str, dias_inv: str, dias_plan: str) -> Locator:
        """Localiza a linha do ativo que corresponde aos dias cadastrados."""
        texto_prazo = f"{dias_inv} / {dias_plan} dias"
        return self.linhas_de_ativos.filter(has_text=nome_ativo).filter(has_text=texto_prazo).last

    def obter_linhas_por_ativo_e_prazo(self, nome_ativo: str, dias_inv: str, dias_plan: str) -> Locator:
        """Todas as linhas do ativo/prazo (permite contar antes e depois do cadastro)."""
        texto_prazo = f"{dias_inv} / {dias_plan} dias"
        return self.linhas_de_ativos.filter(has_text=nome_ativo).filter(has_text=texto_prazo)

    def obter_ultimo_ativo_cadastrado(self, nome_ativo: str) -> Locator:
        """Retorna a última linha inserida na tabela para o ativo informado."""
        return self.obter_linha_por_ativo(nome_ativo)

    def total_de_ativos_listados(self) -> int:
        """Retorna o número atual de registros na tabela, ignorando a mensagem de vazio."""
        self.aguardar_carregamento()
        return self.linhas_de_ativos.count()

    def obter_botao_excluir(self, linha: Locator) -> Locator:
        return linha.locator("[data-testid^='btn-delete-asset-']")

    def excluir_linha(self, linha: Locator):
        """Clica em Excluir na linha informada (usado também na limpeza dos testes).

        Espera a API confirmar o DELETE: sem isso, o teste terminava e fechava o
        navegador antes da exclusão, e os aportes se acumulavam na carteira.
        """
        with self.page.expect_response(
            lambda r: r.request.method == "DELETE" and "/api/investments/" in r.url,
            timeout=30000,
        ):
            self.obter_botao_excluir(linha).click()

    # ================= Integrante 4 — Exclusão e métricas =================
    def _aceitar_dialogo(self, dialog):
        """Aceita alert/confirm da tela e guarda a mensagem exibida."""
        self.mensagens_dialogo.append(dialog.message)
        try:
            dialog.accept()
        except Exception:
            pass  # outro handler já tratou o diálogo

    def excluir_todas_as_linhas(self, linhas: Locator):
        """Exclui uma a uma as linhas encontradas (limpeza de dados de teste)."""
        self.page.wait_for_load_state("networkidle")
        while linhas.count() > 0:
            total_antes = self.linhas_de_ativos.count()
            self.excluir_linha(linhas.last)
            self.page.wait_for_function(
                "([sel, n]) => document.querySelectorAll(sel).length < n",
                arg=["[data-testid^='portfolio-row-']", total_antes],
            )

    def obter_linhas_negativas(self, nome_ativo: str, dias_inv: str, dias_plan: str) -> Locator:
        """Linhas do ativo/prazo com Valor Atual negativo (aporte que deveria ter sido barrado)."""
        texto_prazo = f"{dias_inv} / {dias_plan} dias"
        return (self.linhas_de_ativos.filter(has_text=nome_ativo)
                .filter(has_text=texto_prazo).filter(has_text="-R$"))

    def excluir_primeiro_ativo(self):
        """Clica no botão de exclusão da primeira linha da tabela."""
        self.excluir_linha(self.linhas_de_ativos.first)

    def obter_valor_atual_da_linha(self, linha: Locator) -> float:
        """Lê a coluna 'Valor Atual' (4ª coluna) da linha."""
        return converter_moeda_para_float(linha.locator("td").nth(3).inner_text())

    def somar_coluna_valor_atual(self) -> float:
        """Soma a coluna 'Valor Atual' de todas as linhas da tabela."""
        self.page.wait_for_load_state("networkidle")
        textos = self.linhas_de_ativos.locator("td:nth-child(4)").all_inner_texts()
        return round(sum(converter_moeda_para_float(t) for t in textos), 2)

    def obter_patrimonio_total(self) -> float:
        """Lê o card PATRIMÔNIO ATUAL e devolve o valor numérico."""
        return converter_moeda_para_float(self.card_patrimonio_total.inner_text())

    def obter_texto_patrimonio_total(self) -> str:
        return self.card_patrimonio_total.inner_text()

    def aguardar_patrimonio_igual_a_soma(self, timeout_ms: int = 15000) -> tuple[float, float]:
        """Espera o card PATRIMÔNIO ATUAL alcançar a soma da coluna Valor Atual.

        O card e a tabela podem ser atualizados em momentos diferentes (a API é lenta),
        então lê os dois várias vezes até baterem ou o tempo acabar.
        Devolve (valor_do_card, soma_da_tabela) da última leitura.
        """
        intervalo_ms = 500
        tentativas = max(1, timeout_ms // intervalo_ms)
        for _ in range(tentativas):
            soma = self.somar_coluna_valor_atual()
            card = self.obter_patrimonio_total()
            if abs(card - soma) < 0.02:
                break
            self.page.wait_for_timeout(intervalo_ms)
        return card, soma
