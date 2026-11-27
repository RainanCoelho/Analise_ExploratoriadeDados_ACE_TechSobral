# TEC SOBRAL: tratamento da base de estoque

Trabalho da disciplina **ACE Desenvolvimento e Implementação de Sistemas**, curso de Engenharia de Software do Centro Universitário Santo Agostinho (UNIFSA), Teresina, 2026.

**Integrantes:** Emanuel Cândido da Silva Lima, Rainan Araújo Coelho, Iago Franquel Freitas Sousa, Arthur Andrade Lima e João Pedro Melo Xavier.

Este repositório guarda o tratamento das abas `produto` e `movimentacao` da base simulada do TEC SOBRAL: os notebooks em que o tratamento foi desenvolvido, a pipeline que o repete de forma automática e um painel em Streamlit que apresenta as duas bases tratadas. É a versão da **3ª entrega (04/12)**, que consolida os ajustes feitos desde o diagnóstico inicial.

**Painel online:** [techsobralace.streamlit.app](https://techsobralace.streamlit.app)

---

## 1. O projeto

A loja Priscila Variedades controla o estoque olhando as prateleiras todo dia. Não há registro de entradas, vendas ou correções, então a falta de um produto só é percebida quando ele já acabou. O TEC SOBRAL é um sistema web que registra cada movimentação, mostra quanto há de cada produto e avisa quando algo está acabando.

Para desenvolver e testar o sistema, a equipe trabalha com a planilha `Base_Simulada_TEC_SOBRAL_bruta_ACE.xlsx`, que imita o que o sistema guardaria. Ela tem seis abas:

| Aba | Linhas | O que guarda |
|---|---:|---|
| `produto` | 147 | Itens da loja, com cor, tamanho, preços e estoque |
| `movimentacao` | 20.349 | Entradas, saídas e correções de estoque |
| `categoria` | 10 | Grupos dos produtos (Papelaria, Ferragens...) |
| `usuario` | 4 | Funcionários que usam o sistema |
| `log_alteracao` | 362 | Quem mudou o quê |
| `backup` | 365 | Uma cópia de segurança por dia |

**Escopo deste repositório:** as abas `produto` e `movimentacao`, que são as que alimentam o estoque e os relatórios. A aba `categoria` é usada só para mostrar o nome das categorias no painel.

**Objetivo:** deixar os dados organizados e confiáveis, para que o estoque e os relatórios mostrem a situação real da loja. Na prática, isso significa:

- encontrar os erros da base original (informações faltando, linhas repetidas, escritas diferentes);
- padronizar a escrita, para que "SAIDA", "saída" e "VENDA" contem como a mesma coisa;
- retirar as repetições e tratar os valores muito fora do normal;
- criar gráficos e resumos que ajudem a entender o movimento da loja;
- entregar uma base limpa, pronta para ser usada pelo sistema.

---

## 2. Resultado em números

| | Produtos | Movimentações |
|---|---:|---:|
| Linhas na planilha bruta | 147 | 20.349 |
| Linhas duplicadas removidas | 4 | 40 |
| Valores extremos removidos | 5 | 1.048 |
| **Linhas na base tratada** | **138** | **19.261** |
| Registros mantidos | 93,9% | 94,7% |

O que as bases tratadas mostram:

- **93% das movimentações são saídas** (17.949 de 19.261). Há 1.088 entradas e 224 correções.
- Em unidades, saíram 22.399 e entraram 11.462. As correções somam +80, porque as positivas e as negativas se compensam.
- **94% das movimentações são de até 3 unidades.**
- O produto mais movimentado é a **caneta esferográfica**, com 1.996 unidades.
- O estoque vale **R$ 12.376,94** (quantidade atual × preço de venda). **Utilidades domésticas** é a categoria com mais valor: R$ 2.114,11, ou 17% do total.
- O preço de venda acompanha o de compra (**correlação de 0,99**). Os produtos mais caros tendem a ter estoque menor (correlação de −0,39 com o preço de compra e −0,41 com o de venda).
- Nas movimentações, quantidade, preço e saldo quase não se explicam entre si: a correlação mais forte é −0,30, entre preço unitário e saldo.

---

## 3. Como o trabalho evoluiu

### 3.1 Diagnóstico

O primeiro passo foi contar os problemas diretamente na planilha original, antes de corrigir qualquer coisa. O resumo:

| Problema | Onde | Quantidade |
|---|---|---|
| Linhas repetidas | Movimentações e produtos | 40 e 4 |
| Informação faltando | Código do produto, preço, cor e tamanho | 142, 400, 86 e 115 |
| Escrita diferente | Tipo de movimentação, cor e tamanho | 13 formas de escrever o tipo |
| Preço ou data em formato diferente | Preços e datas | 1.015 preços e 2.913 datas |
| Sinal errado | Quantidade das saídas | 175 |
| Estoque abaixo de zero | Movimentações | 155 |
| Valores muito fora do padrão | Movimentações e produtos | cerca de 1.032 |

Exemplos do que foi encontrado:

- o tipo de movimentação deveria ter três valores, mas aparece de 13 jeitos: `SAIDA`, `saída`, `Saida`, `VENDA`, `ENT`, `ajuste`, `Correção`...;
- a mesma cor escrita como `PRETA`, `Preta`, `preta`, `PRETO` e `Preto`;
- preços como texto, alguns com `R$` na frente e outros com vírgula decimal (`3,59`);
- uma venda de 540 unidades de uma vez só.

### 3.2 Notebooks de tratamento

O tratamento foi desenvolvido no Google Colab, em um notebook por aba:

- `DocumentoACE_Produto.ipynb`
- `DocumentoACE_Movimentacao.ipynb`

Cada etapa tem, antes dela, um texto explicando o que faz e por quê. Os notebooks também geram os gráficos da análise, a normalização, a padronização e a matriz de correlação.

**Primeira versão.** As etapas eram células soltas, rodadas uma depois da outra, e a base tratada ficava só na memória da sessão: nenhum notebook salvava o resultado em arquivo.

**Versão deste repositório.** Cada etapa virou uma função (`padronizar_nome`, `arrumar_precos`, `remover_duplicatas`, `remover_outliers`...). Uma função `pipeline()` chama todas na ordem certa, e a última célula baixa a base tratada em `.xlsx`.

Mesmo assim, três limitações continuaram:

1. **Dependem do Google Drive.** A planilha precisa estar em `MyDrive/TrabalhoACE_TratamentodeDados`, e o código só roda dentro do Colab.
2. **A ordem das células ainda importa.** A contagem de nulos roda antes da `pipeline()`, então mostra os nulos da base bruta (86 em `cor` e 115 em `tamanho`), e não os da base sem duplicatas (83 e 112, os números da seção 4). E rodar a correlação sem as células anteriores dá `NameError: name 'dados' is not defined`.
3. **Os números ficam espalhados** em saídas de células, sem um resumo único de quantas linhas cada etapa tirou.

### 3.3 Versão consolidada (3ª entrega)

Para resolver essas limitações sem mudar o tratamento que o grupo definiu, a 3ª entrega acrescenta:

- **`pipeline.py`:** repete os dois notebooks na mesma ordem, lendo a planilha da pasta do projeto, e salva as bases tratadas em `dados_tratados/`. Roda com um comando e sempre chega aos mesmos números.
- **Um relatório da pipeline** (`relatorio_pipeline.json`), com as linhas antes e depois de cada etapa e o que ela fez.
- **Um painel em Streamlit**, que apresenta o tratamento e as duas bases para quem não vai abrir o código.

A pipeline foi conferida contra os notebooks etapa por etapa: as contagens de duplicatas, sinais corrigidos, preços convertidos, valores extremos, linhas finais, correlações e o valor total do estoque são os mesmos.

```mermaid
flowchart LR
    A["Planilha bruta<br/>Base_Simulada_TEC_SOBRAL_bruta_ACE.xlsx"] --> B["pipeline.py"]
    B --> C["dados_tratados/<br/>CSVs, Excel e relatório"]
    C --> D["Painel Streamlit<br/>app.py"]
    A -. "primeira abertura,<br/>sem dados_tratados/" .-> D
```

---

## 4. Tratamento passo a passo

As etapas abaixo são as dos notebooks, na ordem em que rodam. A ordem importa: por exemplo, as duplicatas só são removidas depois da padronização dos textos, para que `SAIDA` e `saida` na mesma linha contem como repetição.

### 4.1 Aba `produto` (147 → 138 linhas)

| Etapa | O que faz | Resultado |
|---|---|---|
| Padronização dos textos | Em `nome`, `cor` e `tamanho`: tira espaços nas pontas, passa para minúsculas e remove acentos | Nomes distintos: 110 → 99. Cores: 27 → 18. Tamanhos: 12 → 9 |
| Conversão dos preços | Em `preco_compra` e `preco_venda`: tira o `R$`, troca vírgula por ponto e converte para número | 13 e 14 valores no formato `R$ 30,49` convertidos |
| Remoção de duplicatas | Remove linhas idênticas em todas as colunas, mantendo a primeira | 4 removidas (147 → 143) |
| Verificação de nulos | Só conta, não altera | 83 nulos em `cor` e 112 em `tamanho`, mantidos |
| Remoção de valores extremos | Remove a linha se o z-score passar de 3 em `quantidade_atual`, `preco_compra` ou `preco_venda` | 5 removidos (143 → 138): três mochilas escolares, pelo preço, e o caderno brochura e a esponja dupla face, pelo estoque |
| Valor em estoque | Cria `valor_total_estoque` = `quantidade_atual` × `preco_venda` | Total de R$ 12.376,94. A base passa a ter 13 colunas |

### 4.2 Aba `movimentacao` (20.349 → 19.261 linhas)

| Etapa | O que faz | Resultado |
|---|---|---|
| Padronização dos textos | Em `tipo` e `nome_produto`: espaços, minúsculas e acentos | Tipos: 13 → 6 grafias. Nomes de produto continuam 102, agora no mesmo padrão da aba `produto` |
| Remoção de duplicatas | Remove linhas idênticas em todas as colunas | 40 removidas (20.349 → 20.309). Nenhum `id_movimentacao` se repete depois |
| Unificação dos tipos | `ent` → `entrada`, `venda` → `saida`, `ajuste` → `correcao` | Restam 3 tipos |
| Correção do sinal | Saídas com quantidade negativa passam a positivas | 175 corrigidas |
| Conversão do preço unitário | Troca vírgula por ponto e converte para número | 1.015 preços convertidos. 400 ausentes ficam ausentes |
| Remoção de valores extremos | Remove a linha se o z-score passar de 3 em `quantidade`, `preco_unitario` ou `saldo_apos` | 1.048 removidas (748 saídas, 299 entradas e 1 correção) |

Na prática, os limites do z-score ficaram perto de 25,9 unidades, R$ 32,10 de preço e saldo 56.

### 4.3 Análise feita sobre as bases tratadas

Os notebooks também calculam, sem gravar na base tratada:

- **Normalização min-max** para o intervalo de −1 a 1: `2 × (valor − mínimo) / (máximo − mínimo) − 1`;
- **Padronização z-score**: `(valor − média) / desvio-padrão`;
- **Correlação de Pearson** entre as colunas numéricas;
- gráficos de top produtos, quantidade por tipo, quantidade × saldo, custo × venda, estoque por categoria e distribuição de preços.

Tudo isso aparece no painel.

---

## 5. Decisões e por quê

| Decisão | Por quê |
|---|---|
| **Remover valores extremos com z-score acima de 3**, em vez de decidir caso a caso como previa o diagnóstico | Uma regra única é reproduzível e fácil de explicar. O custo é tirar alguns registros que parecem válidos: a esponja dupla face perdeu 242 movimentações, e as mochilas parecem produtos reais de preço alto. A remoção reduz a influência dos extremos, mas deixa lacunas no histórico desses produtos |
| **Manter as correções negativas** | Uma correção pode reduzir o estoque de verdade (produto avariado, vencido, furtado). Só as saídas negativas foram tratadas como erro de digitação, porque uma saída sempre tira produto do estoque |
| **Não estimar preços ausentes** | Inventar um preço mudaria os totais sem base nos dados. Os 400 preços ausentes continuam ausentes, e os cálculos com preço ignoram essas linhas |
| **Manter os nulos de cor e tamanho** | Esses atributos não se aplicam a todo produto: um martelo não tem tamanho e uma peteca não tem cor |
| **Remover acentos e usar minúsculas** | É a forma mais simples de fazer `Camiseta básica` e `camiseta basica` serem o mesmo valor. O efeito colateral é que os nomes ficam sem acento na base tratada |
| **Padronizar antes de remover duplicatas** | Linhas que só diferem na escrita (`SAIDA` e `saida`) também são repetições |
| **Normalização e padronização só para análise** | A base tratada guarda os valores originais, que são os que o sistema usa. As escalas servem para comparar colunas, não para registrar o estoque |
| **A pipeline repete os notebooks sem tratamentos novos** | O painel e os arquivos precisam mostrar os mesmos números que o grupo documentou. Os pontos ainda em aberto ficaram listados (seção 8), não corrigidos às escondidas |

---

## 6. A pipeline (`pipeline.py`)

```
python pipeline.py
```

Lê `Base_Simulada_TEC_SOBRAL_bruta*.xlsx` da pasta do projeto, trata as duas abas e grava em `dados_tratados/`:

| Arquivo | Conteúdo |
|---|---|
| `produto_tratado.csv` | 138 produtos, 13 colunas |
| `movimentacao_tratada.csv` | 19.261 movimentações, 11 colunas |
| `Base_TEC_SOBRAL_tratada.xlsx` | As duas bases, uma por aba |
| `categoria.csv` | Os 10 nomes de categoria |
| `relatorio_pipeline.json` | Data de geração e, para cada etapa, linhas antes, linhas depois e o que foi feito |

Os CSVs saem em UTF-8 com BOM, para os acentos abrirem certo no Excel.

Para usar outra planilha ou outra pasta de saída:

```
python pipeline.py --planilha caminho/da/planilha.xlsx --saida outra_pasta
```

**Como o código está organizado:**

- `padronizar_texto`, `zscore`, `normalizar_min_max` e `marcar_outliers` são as operações usadas pelas duas abas;
- `tratar_produto` e `tratar_movimentacao` fazem as etapas da seção 4, na mesma ordem dos notebooks, e anotam cada uma no relatório;
- `executar` lê a planilha, chama as duas funções e grava os arquivos.

---

## 7. O painel (Streamlit)

```
streamlit run app.py
```

### 7.1 Telas

| Tela | O que mostra |
|---|---|
| **Visão geral** | Antes e depois de cada base, quatro números principais e a lista do que ainda não foi tratado |
| **Tratamento** | Gráfico das linhas removidas por etapa, a tabela das etapas, normalização e padronização (min-max e z-score) e o download das bases tratadas |
| **Produtos** | Filtros por categoria e nome; número de produtos, unidades, valor em estoque e produtos sem estoque; valor por categoria, compra × venda, distribuição do preço de venda, correlação e o cadastro tratado |
| **Movimentações** | Filtros por tipo, categoria e produto; unidades que saíram, entraram e o saldo das correções; os 10 produtos mais movimentados, unidades por tipo, mapa de quantidade × saldo, correlação e a tabela tratada |

### 7.2 Decisões do painel

- **Pensado para o professor avaliar sozinho, no computador**, com tom de apresentação para cliente: o resultado primeiro e rótulos em português comum ("Preço de venda", não `preco_venda`). Nomes de coluna aparecem só nas tabelas e na tela de Tratamento, onde servem para conferir com os notebooks.
- **Título do gráfico diz a conclusão** ("Maior valor: Utilidades domésticas") e é recalculado quando os filtros mudam.
- **Nome da categoria no lugar do número.** As movimentações não têm a categoria, mas o milhar do código do produto é a categoria (4014 → 4) em 100% das linhas, inclusive nas 142 sem `id_produto`.
- **Quantidade × saldo como mapa de densidade**, não como gráfico de dispersão: com 19 mil pontos sobrepostos, a dispersão esconde onde está a maioria.
- **Visual sóbrio**: fundo quase branco, um azul de destaque, fonte IBM Plex Sans e uma cor fixa por tipo de movimentação (saída azul, entrada laranja, correção verde-água). A paleta foi testada para daltonismo. Cores e fonte ficam em `.streamlit/config.toml` e `tema.py`.
- **"Valores extremos"** é o nome usado em todo o painel para os outliers.

### 7.3 Situações cobertas

- **Primeira abertura sem `dados_tratados/`** (como no Streamlit Cloud): o painel roda a pipeline sozinho.
- **Planilha ausente ou com abas renomeadas:** mensagem de erro dizendo o que falta e como conferir.
- **Filtro sem resultado:** aviso com o botão "Limpar filtros". Se a busca for de um produto que saiu como valor extremo, o aviso explica isso.
- **Filtro com poucos registros:** a correlação dá lugar a um aviso quando há menos de 3 registros.
- **Pipeline rodada de novo:** o painel lê a versão nova sem precisar reiniciar.

---

## 8. O que ainda não foi tratado

Pontos que o diagnóstico ou os notebooks encontraram e que continuam na base tratada:

- **Data e hora** das movimentações continuam como texto, em três formatos: `2025-10-01 08:08:36` (16.530 linhas), `01/10/2025 08:26` (2.319) e só a data (412). Por isso o painel não tem gráfico por mês.
- **152 movimentações** terminam com saldo negativo.
- **393 movimentações** estão sem preço unitário e **142** sem o ID do produto.
- **1.010 movimentações** são de produtos que saíram do cadastro como valores extremos.
- **`estoque_minimo`** continua como texto, com valores como `sem` e `-` em 12 produtos.
- **Cor e tamanho** ainda têm formas equivalentes separadas: `preto` e `preta`, `branco` e `branca`, `g` e `grande`.
- **15 nomes** aparecem com mais de um código, somando 57 produtos (por exemplo, a camiseta básica tem 8 códigos, um por cor e tamanho). Pode ser só variação de cor ou tamanho, mas vale conferir.

---

## 9. Como rodar

Precisa de Python 3.10 ou mais novo (testado com 3.12).

```
pip install -r requirements.txt
python pipeline.py
streamlit run app.py
```

O painel abre em `http://localhost:8501`. O segundo comando é opcional: sem `dados_tratados/`, o painel gera as bases na primeira abertura.

### Versão publicada

O painel está no Streamlit Community Cloud, em [techsobralace.streamlit.app](https://techsobralace.streamlit.app).

No plano gratuito, o app dorme depois de um tempo sem visitas. Quem abrir nesse momento vê o botão "Yes, get this app back up!". Depois de acordar, o painel leva cerca de 30 segundos para gerar as bases tratadas.

---

## 10. Estrutura do repositório

```
Base_Simulada_TEC_SOBRAL_bruta_ACE.xlsx                      planilha original
Base_Simulada_TEC_SOBRAL_bruta_Planilha_Produto (1).csv      aba produto exportada em CSV, sem tratamento
Base_Simulada_TEC_SOBRAL_bruta_Planilha_Movimentação.csv     aba movimentacao exportada em CSV, sem tratamento
DocumentoACE_Produto.ipynb                                   notebook da aba produto
DocumentoACE_Movimentacao.ipynb                              notebook da aba movimentacao
pipeline.py                                                  tratamento automático das duas abas
app.py                                                       entrada do painel e navegação
dados.py                                                     leitura das bases para o painel
tema.py                                                      cores, gráficos e formatação em pt-BR
paginas/
    visao_geral.py
    tratamento.py
    produtos.py
    movimentacoes.py
.streamlit/config.toml                                       tema do painel
requirements.txt                                             bibliotecas necessárias
```

`dados_tratados/` é criada pela pipeline e não precisa estar no repositório.
