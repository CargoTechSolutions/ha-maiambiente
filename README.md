# Maiambiente → Home Assistant

Calendário de recolha de resíduos do concelho da **Maia** dentro do Home
Assistant: qual é a próxima recolha, o que pôr à porta hoje e amanhã, e um
calendário com o ano inteiro.

Sem login, sem OCR e sem serviços a meio do caminho. Fala diretamente com a
consulta pública da [Maiambiente](https://www.maiambiente.pt).

<p align="center">
  <img src="icons/indiferenciados.png" height="70" alt="indiferenciados">
  <img src="icons/papel.png" height="70" alt="papel e cartão">
  <img src="icons/alimentares.png" height="70" alt="resíduos alimentares">
  <img src="icons/embalagens.png" height="70" alt="embalagens">
  <img src="icons/vidro.png" height="70" alt="vidro">
  <img src="icons/jardim.png" height="70" alt="resíduos de jardim">
</p>

---

## Três formas de usar

| | O que é | Para quem |
|---|---|---|
| **1. Integração própria** (`custom_components/maiambiente`) | Custom integration com config flow: procura a rua, escolhe o número, e cria as entidades. Ícones dos contentores incluídos. | Quem quer o mais simples e completo. |
| **2. Fonte para o `waste_collection_schedule`** (`waste_collection_schedule/`) | Um *source module* para a integração [mampfes/hacs_waste_collection_schedule](https://github.com/mampfes/hacs_waste_collection_schedule). | Quem já usa essa integração e quer os cartões e sensores dela. |
| **3. Scripts + package YAML** (`cli/`, `homeassistant/`) | Um script que gera JSON e `.ics`, e um package de HA que os consome. | Quem não quer instalar integrações, ou quer o `.ics` para outro calendário. |

---

## 1. Integração própria

### Instalação

**Via HACS**: Integrações → ⋮ → *Repositórios personalizados* → este repositório,
categoria *Integration* → instalar → reiniciar o Home Assistant.

**À mão**: copiar `custom_components/maiambiente/` para `/config/custom_components/`
e reiniciar.

Depois: *Definições → Dispositivos e serviços → Adicionar integração → Maiambiente*.

Escreva parte do nome da rua, escolha-a da lista e escolha o número de porta.
**A pesquisa da Maiambiente ignora as preposições**: procure `Vieira Carvalho`,
não `Vieira de Carvalho`.

### Entidades

| Entidade | O que dá |
|---|---|
| `sensor.<morada>_proxima_recolha` | Descrição do próximo fluxo. Atributos: `data`, `dias`, `quando`, `fluxos`, `hoje`, `amanha`, `por_fluxo`, `circuitos`, `calendario_ate` |
| `sensor.<morada>_dias_ate_a_recolha` | Dias que faltam |
| `sensor.<morada>_recolha_de_hoje` / `_de_amanha` | O que é recolhido nesses dias |
| `sensor.<morada>_<fluxo>` | Data da próxima recolha de cada fluxo (`device_class: date`) |
| `binary_sensor.<morada>_por_o_contentor_hoje` / `_amanha` | Ligado quando há recolha |
| `calendar.<morada>_recolha_de_residuos` | O ano inteiro, um evento por fluxo |

A recolha é a partir das **14:00** (configurável nas opções da integração):
depois dessa hora os sensores deixam de apontar para hoje e passam ao dia
seguinte.

### Exemplo de automação

```yaml
automation:
  - alias: "Recolha, aviso na véspera"
    triggers:
      - trigger: state
        entity_id: binary_sensor.a_minha_morada_por_o_contentor_amanha
        to: "on"
    actions:
      - action: notify.mobile_app_telemovel
        data:
          title: "Amanhã há recolha"
          message: >-
            Pôr à porta: {{ state_attr('binary_sensor.a_minha_morada_por_o_contentor_amanha',
                                       'descricao') | join(', ') }}
```

---

## 2. Fonte para o `waste_collection_schedule`

Copie os dois ficheiros para dentro da integração já instalada:

```
waste_collection_schedule/source/maiambiente_pt.py
  → /config/custom_components/waste_collection_schedule/waste_collection_schedule/source/
waste_collection_schedule/service/Maiambiente.py
  → /config/custom_components/waste_collection_schedule/waste_collection_schedule/service/
```

```yaml
waste_collection_schedule:
  sources:
    - name: maiambiente_pt
      args:
        rua: "Rua Engenheiro Duarte Pacheco (Cidade Da Maia (Maia))"
        numero: "Biblioteca da Maia"
```

Já existe uma fonte portuguesa no upstream (`cm_lisboa_pt`, Câmara Municipal de
Lisboa); esta é a segunda, e a primeira que lê o calendário a partir da
geometria de um PDF em vez de uma API. Está submetida em
[mampfes/hacs_waste_collection_schedule#7230](https://github.com/mampfes/hacs_waste_collection_schedule/pull/7230).

---

## 3. Linha de comandos

Só precisa da **Pillow** (e do `requests`, para ir buscar o PDF).

```bash
# encontrar o nome exato do arruamento
python3 cli/maiambiente_recolha.py --procurar "Duarte Pacheco"

# calendário de uma morada
python3 cli/maiambiente_recolha.py \
        --rua "Rua Engenheiro Duarte Pacheco (Cidade Da Maia (Maia))" \
        --numero "Biblioteca da Maia" \
        --json recolha.json --ics recolha.ics

# verificação periódica: só reescreve se o calendário do circuito mudou
python3 cli/maiambiente_recolha.py \
        --rua "Rua Engenheiro Duarte Pacheco (Cidade Da Maia (Maia))" \
        --numero "Biblioteca da Maia" \
        --se-mudou recolha.json --json recolha.json

# a partir de um PDF já descarregado
python3 cli/maiambiente_recolha.py --pdf calendario.pdf --ano 2026
```

`homeassistant/packages/recolha_lixo.yaml` é um package de HA que consome esse
JSON através do `homeassistant/scripts/proxima_recolha.py` (que só usa a
biblioteca padrão, por isso corre em qualquer sítio).

---

## Como é que isto funciona

### A consulta pública

`https://servicos.maiambiente.pt/cal<ANO>/ajax_refresh.php` (POST) encadeia:

| `type` | entra | sai |
|---|---|---|
| `arruamento<ANO>` | `keyword` | lista de arruamentos |
| `numeropolicia<ANO>` | `keyword` = arruamento | números de porta, com `idcal` e `idunico` |
| `circuito` | `keyword` + `numeropolicia` | códigos de circuito |

E depois `cal<ANO>.php?idcal=…&idunico=…&type=logcircuito<ANO>&morada=…&numeropolicia=…`
devolve o PDF do calendário anual.

**Tudo tem o ano no caminho**, por isso o ano é sempre um parâmetro e a morada é
re-resolvida a cada ano: o `idcal` de um ano não é necessariamente válido no
seguinte. A integração guarda os anos lado a lado e funde as recolhas, o que
resolve a passagem de dezembro para janeiro sem buracos.

### O PDF é uma imagem, e mesmo assim não é preciso OCR

O miolo do PDF é um bitmap. Cada dia é um círculo de cor chapada numa grelha
regular: 12 blocos de mês (3 linhas × 4 colunas, o grupo mais à direita é
Jan/Fev/Mar), dentro de cada bloco 7 linhas (seg…dom) e as semanas da direita
para a esquerda.

Ou seja:

* a **data** sai da geometria: bloco → mês, linha → dia da semana, coluna → semana;
* o **fluxo** sai da cor.

Os números impressos dentro dos círculos nunca são lidos. A grelha é ancorada
nas **barras verde-escuras com o nome do mês**, que existem sempre, mesmo que um
circuito não recolha a algum dia da semana.

A paleta vem da legenda do próprio calendário:

| cor | fluxo |
|---|---|
| `#5BA032` verde | Vidro |
| `#FCBA08` âmbar | Embalagens de plástico e metal |
| `#0F80C3` azul | Papel e cartão |
| `#935954` castanho | Resíduos alimentares |
| `#ABD29B` verde-claro | Resíduos de jardim |
| `#B2B2B2` cinzento | Resíduos indiferenciados |
| `#E30513` vermelho | Não haverá recolha |

Um dia pode ter **dois fluxos**: nas compensações de feriado o círculo aparece
dividido ao meio. Os dois são devolvidos.

Os bitmaps vêm em `/FlateDecode` com `/Predictor 15`, que é exatamente a
codificação de um `IDAT` de PNG, por isso o stream é embrulhado num PNG válido
e descodificado pela Pillow. Sem poppler, sem MuPDF, sem numpy.

### Duas coisas que mudam o desenho de tudo

* **O calendário é do circuito, não da morada.** Moradas do mesmo circuito
  recebem exatamente o mesmo PDF.
* **O nome do PNG embutido no PDF é uma chave de conteúdo** (por exemplo
  `20502edbd9f2_2026.png`). Se não mudou, o calendário não mudou, o que dá para
  verificar sem reprocessar nada.

Por isso o PDF é ido buscar no máximo uma vez por mês, e o resto do tempo o
cálculo é local.

### Armadilhas

* A pesquisa de arruamento **ignora "de", "da", "das"**.
* O servidor devolve **HTTP 403** a pedidos em rajada, com um intervalo mínimo
  de 1,5 s entre pedidos.
* Alguns números de porta são compostos (`76, 1`, `118, Rc`) e têm de ser usados
  tal como aparecem na lista.
* **Os servidores da Maiambiente mandam a cadeia TLS incompleta.** Enviam só o
  certificado folha e omitem o intermediário (`GlobalSign GCC R6 AlphaSSL CA
  2025`) que o liga à raiz de confiança. Os browsers safam-se porque vão buscá-lo
  ao endereço AIA do certificado; o Python não vai, e falha com
  `CERTIFICATE_VERIFY_FAILED`. O `lib/tls.py` fornece esse intermediário, e a
  verificação continua toda ligada, ao contrário de um `verify=False`. O
  certificado fixado expira a 2027-05-21 e há um teste que rebenta 60 dias antes
  disso. A correção a sério é do lado deles.
* A área de cliente autenticada (`www.maiambiente.pt/cliente/…`) tem os mesmos
  dados em HTML, mas o login está atrás de reCAPTCHA e a paginação do
  "Mostrar Mais" devolve erro 500. Daí a via pública.

---

## Testes

```bash
pip install pillow
python3 -m unittest discover -s tests -v      # 12 testes
ruff check . && ruff format --check .         # mesmas regras do upstream
```

Os testes desenham um calendário sintético com a mesma geometria (incluindo dias
com dois fluxos, dias sem recolha e um circuito que recolhe todos os dias),
embrulham-no num PDF com o mesmo filtro e verificam que o leitor devolve
exatamente o horário desenhado. Não é preciso, nem seria correto, publicar o
PDF de uma morada real.

---

## In English

Home Assistant support for the household waste collection calendar of **Maia,
Portugal**, published by Maiambiente. No login and no OCR: the public lookup
resolves street → house number → collection circuit → yearly PDF, and the PDF's
bitmap is read *geometrically*: the month block, weekday row and week column
give the date, the fill colour gives the waste stream. Ships as a HACS custom
integration, as a source module for `hacs_waste_collection_schedule`, and as a
CLI that emits JSON and iCalendar.

---

## Licença

MIT. Não afiliado à Maiambiente, E.M.
