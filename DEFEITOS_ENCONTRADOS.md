# Defeitos encontrados no InvestApp

Relatório de defeitos reais da aplicação detectados pela suíte de UI (item 10.3 do roteiro do Laboratório 4).
Todos foram confirmados manualmente no site: http://investapp-frontend.s3-website-us-east-1.amazonaws.com/

Os testes listados **falham de propósito**: eles estão corretos e acusam o erro da aplicação.

| # | Severidade | Módulo | Detecção |
|---|---|---|---|
| 1 | Alta | Gerenciar Taxas (US05) | Automática |
| 2 | Alta | Carteira (US02) | Automática |
| 3 | Alta (segurança) | API | Manual |
| 4 | Alta | Simulador de Rentabilidade (US03) | Manual |
| 5 | Média | Carteira — Patrimônio (US02) | Automática |

---

## Defeito 1 — Taxa salva não aparece na tela

- **Módulo:** Gerenciar Taxas (AssetManager.jsx — US05)
- **Passos para reproduzir:**
  1. Fazer login.
  2. Abrir a aba **Gerenciar Taxas**.
  3. Informar `7.25` para a **Poupança** e salvar.
- **Resultado esperado:** a coluna da Poupança passa a exibir 7.25% a.a.
- **Resultado obtido:** a tela mostra "Sua taxa personalizada para Poupança foi salva com sucesso!", mas a coluna continua em **6.17% a.a.**
- **Causa provável:** a API mantém 10 registros "Poupança" com taxas diferentes; o salvamento atualiza um deles e a tela sempre exibe o primeiro.
- **Testes que detectam:** `test_alterar_taxa_atualiza_coluna_salva`, `test_taxa_alterada_persiste_apos_navegar`

## Defeito 2 — Aporte negativo é aceito

- **Módulo:** Carteira (Portfolio.jsx — US02)
- **Passos para reproduzir:**
  1. Fazer login e abrir a aba **Carteira**.
  2. Cadastrar um aporte com quantidade `-200`.
- **Resultado esperado:** mensagem de erro e aporte não gravado.
- **Resultado obtido:** nenhuma mensagem de erro (o campo não tem valor mínimo); o aporte é gravado com valores negativos, por exemplo `Poupança 77 / 365 dias -R$ 202,54`.
- **Testes que detectam:** `test_cadastro_aporte_ddt_pom[...-200.00...False]`, `test_aporte_negativo_exibe_erro`

## Defeito 3 — API sem autenticação e dados compartilhados

- **Módulo:** Backend (FastAPI)
- **Passos para reproduzir:** chamar `GET /api/assets` sem enviar token.
- **Resultado esperado:** `401 Unauthorized`, conforme a documentação do Swagger, que exige login.
- **Resultado obtido:** a API responde normalmente e lista ativos de teste de outras turmas (`ATIVO_TESTE_UPSERT_QA`, `string`, ...).
- **Detecção:** verificação manual (fora do escopo dos testes de UI).

## Defeito 4 — Simulador mostra o mesmo valor para todos os CDB

- **Módulo:** Simulador de Rentabilidade (YieldSimulator.jsx — US03)
- **Passos para reproduzir:**
  1. Ter mais de um aporte em CDB na carteira.
  2. Abrir **Simulador Rentabilidade**.
- **Resultado esperado:** cada CDB com a sua projeção; com taxa de 10,50% a.a. o rendimento é de cerca de 0,83%/mês.
- **Resultado obtido:** todas as colunas "CDB" exibem o mesmo valor (**-R$ 105,93**) e **+0,00%/mês**.
- **Causa provável:** o simulador identifica os aportes pelo nome e repete os dados do primeiro CDB, que é um aporte negativo.
- **Problema relacionado:** é criada uma coluna por aporte (190 colunas) em vez de uma por ativo.
- **Detecção:** verificação manual.

## Defeito 5 — Card de patrimônio zerado

- **Módulo:** Carteira — métricas (Portfolio.jsx — US02)
- **Passos para reproduzir:** abrir a **Carteira** com muitos aportes cadastrados.
- **Resultado esperado:** "PATRIMÔNIO ATUAL" e "PROJEÇÃO FUTURA TOTAL" com os valores consolidados.
- **Resultado obtido:** ambos mostram **R$ 0,00**; o console do navegador registra erro HTTP 400 em uma chamada da API.
- **Teste que detecta:** `test_patrimonio_total_recalcula_apos_exclusao`

---

## Observação de ambiente (não é defeito da aplicação)

A carteira do usuário de teste é compartilhada entre os integrantes e acumula aportes. Isso deixa a API lenta e pode
causar falhas por tempo. Antes da execução final, rode `python limpar_carteira.py`.