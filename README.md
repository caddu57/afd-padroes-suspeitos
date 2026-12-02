# AFD – Identificação de padrões suspeitos em arquivos

Ferramenta em linha de comando que usa um **Autômato Finito Determinístico (AFD)** para
dizer se um arquivo é suspeito: ela procura, de uma só vez e lendo cada byte uma única
vez, um conjunto de assinaturas (sequências de bytes) conhecidas. Projeto da disciplina
de Teoria da Computação.

Além do verificador, o repositório reúne o material usado no artigo: o **AFN** e a
**construção de subconjuntos** (AFN → AFD), a ligação com o **KMP**, diagramas e
autômatos para o **JFLAP**, e **experimentos reprodutíveis** (estados, tempo e comparação
com o **YARA**).

```text
$ python -m afd samples/exemplo_binario.exe -v
samples/exemplo_binario.exe: SUSPEITO
  - BIN-WriteProcessMemory (termina no offset 17)
  - BIN-CreateRemoteThread (termina no offset 36)
```

## Sumário

- [Instalação](#instalação)
- [Uso](#uso)
- [Como funciona](#como-funciona)
- [Estrutura do repositório](#estrutura-do-repositório)
- [Diagramas e validação no JFLAP](#diagramas-e-validação-no-jflap)
- [Amostras de teste](#amostras-de-teste)
- [Testes](#testes)
- [Experimentos e medições reprodutíveis](#experimentos-e-medições-reprodutíveis)
- [Limitações conhecidas](#limitações-conhecidas)
- [Segurança](#segurança)
- [Fluxo de trabalho e equipe](#fluxo-de-trabalho-e-equipe)

## Instalação

Requer **Python 3.9 ou superior** (por causa de `random.randbytes` e `ElementTree.indent`,
usados pelos scripts; o projeto foi executado com 3.13 e 3.14). O pacote `afd` usa somente
a biblioteca padrão; as dependências do `requirements.txt` servem aos testes e aos
experimentos.

```bash
git clone https://github.com/caddu57/afd-padroes-suspeitos.git
cd afd-padroes-suspeitos
git checkout develop
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

| Dependência | Para que serve | Obrigatória? |
|---|---|---|
| `pytest` | testes (`tests/`) e `bench.py --com-testes` | só para testar |
| `matplotlib` | gráficos (`graficos.py`) | só para os gráficos |
| `yara-python==4.5.4` | comparação com o YARA (`comparar_yara.py`) | só para a comparação |

Se a instalação do `yara-python` falhar por causa do OpenSSL (visto com Python 3.14 no
Linux), compile-o sem OpenSSL antes de rodar o `requirements.txt`. O verificador e os
testes funcionam sem ele.

## Uso

```bash
python -m afd arquivo.bat            # LIMPO (código 0) ou SUSPEITO (código 1)
python -m afd arquivo.vbs -v         # lista os padrões encontrados
python -m afd --dot afd.dot --fail   # exporta o AFD para o Graphviz
dot -Tpng afd.dot -o afd.png
pytest                               # roda os testes
```

### Opções da linha de comando

| Opção | O que faz |
|---|---|
| `arquivo` | arquivo a verificar (obrigatório, exceto com `--dot`) |
| `-v`, `--verbose` | lista cada padrão encontrado e o offset em que ele termina |
| `--dot SAIDA.dot` | exporta o AFD em formato Graphviz e sai, sem verificar nada |
| `--fail` | com `--dot`, desenha também os **links de falha** (tracejados) |
| `--completo` | com `--dot`, desenha também as **transições de retorno** (as que não voltam a q0) |
| `--padroes P [P ...]` | com `--dot`, usa estes padrões de texto em vez das assinaturas, para gerar um AFD pequeno para figuras |

Exemplo: o AFD clássico do exemplo `{he, she, his, hers}` com links de falha:

```bash
python -m afd --dot pequeno.dot --padroes he she his hers --fail
dot -Tpng pequeno.dot -o pequeno.png
```

Sem `--padroes`, o `--dot` desenha o AFD de todas as assinaturas (um único autômato
case-insensitive, com 180 estados, grande demais para uma figura legível).

### Códigos de saída

| Código | Significado |
|---|---|
| `0` | arquivo **limpo** (ou `--dot` concluído) |
| `1` | arquivo **suspeito** |
| `2` | erro ao ler o arquivo (não existe, sem permissão) ou argumentos inválidos |

O offset exibido com `-v` é a posição (a partir de 0) do **último byte** do padrão
encontrado.

### Uso como biblioteca

```python
from afd import DFA, Scanner

# AFD de um conjunto de padrões qualquer
dfa = DFA({"he": b"he", "she": b"she", "his": b"his", "hers": b"hers"})
dfa.scan_bytes(b"ushers")        # [('he', 3), ('she', 3), ('hers', 5)] (nomes e offsets)

# Verificador completo (assinaturas do projeto + regra de veredito)
relatorio = Scanner().scan_file("samples/script_exemplo.bat")
relatorio.suspicious, relatorio.matches
```

## Como funciona

### 1. Assinaturas (`afd/signatures.py`)

Cada assinatura é um padrão de bytes (`Signature`) com nome, se ignora maiúsculas e
minúsculas (`nocase`) e se é **forte** ou **fraca**. A base é didática: tem 11 assinaturas
para os arquivos de teste simulados do projeto.

| Tipo | Assinaturas |
|---|---|
| Forte | `EICAR-Test-File` (string padrão de teste de antivírus, inofensiva) |
| Fracas, scripts `.bat` | `powershell -enc`, `powershell -nop`, `certutil -urlcache`, `bitsadmin /transfer`, `currentversion\run` |
| Fracas, scripts `.vbs` | `wscript.shell`, `msxml2.xmlhttp`, `adodb.stream` |
| Fracas, binários | `WriteProcessMemory`, `CreateRemoteThread` (strings de API usadas em injeção de código) |

**Regra de veredito:** o arquivo é **suspeito** se aparecer **uma** assinatura forte **ou**
pelo menos `WEAK_THRESHOLD = 2` assinaturas fracas **distintas**. Um único indício fraco
não basta, o que reduz falsos positivos (o limite foi revisado na T07 e mantido em 2).

### 2. O AFD (`afd/dfa.py`)

A classe `DFA` constrói o autômato em duas etapas (ideia do Aho-Corasick):

1. **Trie** de todos os padrões: as transições "para frente".
2. **Busca em largura** que completa a função de transição δ(q, a) para **todo estado e
   todo símbolo**, com as transições de retorno por sufixo. O resultado é um AFD **total**:
   cada byte lido causa exatamente uma transição, sem retrocesso, então a varredura leva
   tempo O(n).

Definição formal: **M = (Q, Σ, δ, q0, F)**, com Σ = {0..255} (bytes), q0 = 0 e
F = { q | out[q] ≠ ∅ } (estados em que algum padrão termina, inclusive como sufixo).
Para cada estado a classe guarda também o **link de falha** (`fail`), a profundidade na
trie (`depth`) e o conjunto de padrões que terminam ali (`out`).

Com `ignore_case=True`, as letras A–Z são convertidas para minúsculas antes de entrar no
autômato (só ASCII).

### 3. O verificador (`afd/scanner.py`)

O `Scanner` usa **dois AFDs**, um para as assinaturas *case-sensitive* e outro para as
*case-insensitive* (183 estados no total para as 11 assinaturas atuais). Ele lê o arquivo em
blocos de 64 KB e **mantém o estado do autômato entre os blocos**, então um padrão que
atravessa a fronteira de dois blocos também é encontrado e o arquivo nunca é carregado
inteiro na memória. Depois aplica a regra de veredito e devolve um `Report`
(`suspicious` e a lista `matches` de pares `(nome, offset)`).

### 4. AFN e construção de subconjuntos (`afd/nfa.py`, `afd/subset.py`)

- `NFA` é o **AFN** do mesmo problema: um estado inicial q0 com laço em todos os símbolos
  (lê qualquer coisa antes do padrão) mais uma cadeia de estados por padrão. Não usa
  transições-ε e tem `1 + soma dos tamanhos dos padrões` estados. O não determinismo vem do
  laço de q0: ao ler o primeiro símbolo de um padrão, o AFN vai para q0 **e** para a cadeia.
- `subset_construction(nfa)` converte o AFN em AFD pela **construção de subconjuntos**,
  criando só os conjuntos **alcançáveis** a partir de {q0}. Símbolos que não aparecem em
  nenhum padrão levam sempre a q0 e não são calculados. O método `table()` imprime a tabela
  de transições legível, útil para o artigo.
- Os testes confirmam que o AFD obtido por subconjuntos é **equivalente** ao AFD construído
  diretamente (mesmos achados e mesmo número de estados).

### 5. KMP (`afd/kmp.py`)

Para **um** padrão, a tabela de falha do KMP é exatamente o que gera as transições de
retorno do AFD. O KMP calcula o retorno na hora (um `while` a cada byte); o AFD o
pré-calcula na tabela δ. Mesma linguagem e mesma complexidade O(n), mas o AFD faz uma
transição por byte, sem laço interno. O módulo traz `failure_table`, `kmp_search`,
`kmp_automaton` (AFD construído a partir da tabela de falha) e `compare`:

```bash
python -m afd.kmp            # compara KMP x AFD com o padrão abcabd
python -m afd.kmp outro      # ou com outro padrão
```

## Estrutura do repositório

```text
afd/                      pacote do verificador (só biblioteca padrão)
  dfa.py                  AFD (trie + busca em largura) e exportação Graphviz
  nfa.py                  AFN
  subset.py               construção de subconjuntos (AFN -> AFD)
  kmp.py                  KMP e sua relação com o AFD
  signatures.py           assinaturas e WEAK_THRESHOLD
  scanner.py              veredito (dois AFDs, leitura em blocos de 64 KB)
  cli.py, __main__.py     linha de comando (python -m afd)
samples/                  arquivos simulados e gerar_samples.py
tests/                    testes (pytest)
docs/
  figuras/                diagramas do AFD pequeno (Graphviz) e capturas do JFLAP
  jflap/                  autômatos .jff, casos de teste e prints de validação
  graficos/               gráficos do artigo (gerados por graficos.py)
resultados/               medições por máquina (<nome>.json) e resultados/yara/
bench.py                  testes e medições reprodutíveis
comparar.py               cruza os resultados das máquinas
comparar_yara.py          compara o AFD com o YARA
graficos.py               gera os gráficos a partir dos resultados
gerar_jff.py              gera os autômatos .jff e os casos de teste do JFLAP
requirements.txt          dependências opcionais (testes, gráficos, YARA)
```

## Diagramas e validação no JFLAP

O AFD completo é grande demais para conferir à mão, então a validação usa o AFD pequeno
de `{he, she, his, hers}` (10 estados), gerado pela mesma classe `DFA`.

![AFD pequeno: trie de he, she, his e hers](docs/figuras/afd_pequeno.png)

Em `docs/figuras/` há três versões do diagrama: `afd_pequeno.png` (só a trie),
`afd_pequeno_falha.png` (com links de falha) e `afd_pequeno_completo.png` (com as
transições de retorno), além de capturas do JFLAP (`afd_jflap.jff.jpg`, `afn_jflap.jff.png`).

```bash
python gerar_jff.py
```

Cria em `docs/jflap/`:

| Arquivo | Conteúdo |
|---|---|
| `afd_pequeno.jff` | AFD **detector**: aceita se a entrada **termina** em um padrão |
| `afd_pequeno_contem.jff` | AFD da **linguagem** Σ\*(he \| she \| his \| hers)Σ\*: aceita se a entrada **contém** um padrão (os estados finais viram um único estado absorvente) |
| `casos_de_teste.md` | entradas, resultado esperado (Accept/Reject) e caminho de estados |

O alfabeto dos `.jff` é {h, e, s, i, r, x}, em que `x` representa "qualquer outro símbolo".
O próprio `gerar_jff.py` relê os `.jff` gerados e confere cada caso contra o AFD do código
antes de gravar a tabela.

**Para conferir no JFLAP:** abra o `.jff` (File → Open), vá em **Input → Multiple Run**, cole
as entradas de `casos_de_teste.md` e compare Accept/Reject. Os prints dessa validação estão
em `docs/jflap/prints/`.

## Amostras de teste

A pasta `samples/` tem arquivos **simulados e inofensivos**, gerados por:

```bash
python samples/gerar_samples.py
```

| Arquivo | Esperado |
|---|---|
| `script_exemplo.bat`, `script_exemplo.vbs` | suspeito (dois indícios fracos, só em comentários) |
| `exemplo_binario.exe` | suspeito (binário falso, só as duas strings de API) |
| `eicar.bin` | suspeito (indício forte); **não é versionado** (`samples/.gitignore`) |
| `limpo.bat`, `limpo.vbs`, `limpo.bin` | limpo (usados para medir falsos positivos) |

O antivírus pode apagar o `eicar.bin` do disco. Nos testes de unidade o EICAR é montado em
memória; nos testes de integração, se o arquivo não puder ser criado, o teste do EICAR é
pulado.

## Testes

```bash
pytest
```

| Arquivo | O que cobre |
|---|---|
| `tests/test_afd.py` | `DFA` e `Scanner`: Aho-Corasick clássico, sobreposição, offsets, *ignore case*, padrão que atravessa blocos, AFD total, EICAR, indício fraco x dois fracos, arquivos grandes, exportação `.dot` |
| `tests/test_nfa.py` | AFN: exemplo clássico, não determinismo, número de estados, equivalência com o AFD |
| `tests/test_subset.py` | subconjuntos: estado inicial, finais, só conjuntos alcançáveis, mesmo número de estados da construção direta, equivalência aleatória, tabela |
| `tests/test_kmp.py` | tabela de falha, busca, autômato do KMP idêntico ao AFD de um padrão, equivalência aleatória |
| `tests/test_cli.py` | integração: executa `python -m afd` em cada arquivo de `samples/` e confere o código de saída (0 limpo, 1 suspeito) |
| `tests/test_cli_dot.py` | opções `--dot`, `--padroes` e `--completo` |

## Experimentos e medições reprodutíveis

Os testes e as medições do artigo são feitos **por mais de uma pessoa, em máquinas
diferentes**, e depois cruzados. O procedimento é o mesmo para todos.

**1. Preparar o ambiente:** veja [Instalação](#instalação).

**2. Rodar testes e medições** (troque `seunome` pelo seu nome, em minúsculas):

```bash
git checkout develop && git pull
python bench.py --nome seunome --com-testes
```

O script leva de 10 a 30 segundos e:
- roda a suíte `pytest` e registra quantos testes passaram (`--com-testes`);
- mede **estados × assinaturas**: as assinaturas reais (as primeiras *k*) e 10 a 1000
  padrões sintéticos aleatórios de 8 bytes;
- compara **AFN × AFD**: construção de subconjuntos × construção direta;
- mede **tempo × tamanho do arquivo** (1, 2, 4 e 8 MB, com uma ocorrência de EICAR no
  meio), com a **mediana** de 5 repetições (`--repeticoes N` muda isso);
- registra os dados da máquina (SO, CPU, núcleos, RAM e versão do Python).

As entradas são geradas com **semente fixa** (`SEED = 2026`), então todo mundo mede
exatamente os mesmos dados. O resultado é salvo em `resultados/seunome.json`.

**3. Enviar o resultado:**

```bash
git checkout -b resultados-seunome
git add resultados/seunome.json
git commit -m "Resultados de seunome"
git push -u origin resultados-seunome
```

Abra um PR para a `develop`.

**4. Cruzar os resultados** (precisa de pelo menos 2 arquivos em `resultados/`):

```bash
python comparar.py
```

O comparador separa o que **deve ser igual** em todas as máquinas (número de estados,
detecções e seus checksums) do que **varia com a máquina** (tempo e vazão). Se algo que
deveria ser igual divergir, ele avisa e termina com código 1. Divergência costuma indicar
versão de Python diferente ou código desatualizado (`git pull` antes de rodar).

**5. Gerar os gráficos do artigo** (precisa do `matplotlib`):

```bash
python graficos.py
```

Cria em `docs/graficos/`: estados × padrões, estados × assinaturas, tempo × tamanho (uma
linha por máquina), vazão, tempo de construção e AFN × AFD. Rode depois de juntar os
`resultados/*.json` de todos.

![Tempo × tamanho do arquivo](docs/graficos/tempo_x_tamanho.png)

**6. Comparar com o YARA** (precisa do `yara-python`):

```bash
python comparar_yara.py --nome seunome
```

Gera regras do YARA a partir das **mesmas assinaturas** (com `nocase` onde cabe) e compara,
sobre os mesmos dados do `bench.py`, as **detecções** (cada par assinatura e offset do último
byte, mais o veredito) e o **tempo de varredura em memória**. O resultado vai para
`resultados/yara/seunome.json`, em subpasta para não ser lido pelo `comparar.py` nem pelo
`graficos.py`. O script termina com código 1 se houver divergência entre o AFD e o YARA.
Opções: `--repeticoes N` e `--tamanhos MB [MB ...]`.

### O que as medições mostram (resultados versionados em `resultados/`)

- **Números determinísticos conferem entre as máquinas:** estados, AFN × AFD e detecções são
  idênticos (`comparar.py` termina sem divergências).
- **Estados:** as 11 assinaturas reais geram 180 estados (AFD único case-insensitive). Com
  padrões aleatórios de 8 bytes o número de estados fica um pouco abaixo do limite 8·N + 1
  (por exemplo, 7241 estados para 1000 padrões, contra 8001), pois padrões que compartilham
  prefixo compartilham estados.
- **AFN × AFD:** a construção de subconjuntos chega ao mesmo número de estados da construção
  direta.
- **Tempo:** cresce linearmente com o tamanho do arquivo, com vazão praticamente constante
  (O(n)). Em Python a vazão fica na ordem de 10 MB/s e varia bastante entre máquinas
  (de cerca de 3 a 16 MB/s nos resultados atuais); compare as **tendências**, não os valores
  absolutos.
- **YARA:** o AFD e o YARA encontram exatamente as mesmas detecções, e o YARA (código C
  otimizado) foi de cerca de 38 a 65 vezes mais rápido nas máquinas medidas. O AFD deste
  projeto é uma implementação didática em Python, então a comparação serve como referência de
  correção e de ordem de grandeza.

## Limitações conhecidas

- **Casamento exato de bytes:** não há expressões regulares nem curingas. Código ofuscado,
  cifrado ou compactado não é detectado.
- **Falsos positivos:** scripts e ferramentas legítimas que tenham dois indícios fracos
  distintos (por exemplo `msxml2.xmlhttp` e `adodb.stream`) são marcados como suspeitos.
  A limitação foi documentada e testada na T07.
- **Assinaturas didáticas:** a base de 11 assinaturas existe para os arquivos simulados do
  projeto e não substitui um antivírus.
- **Maiúsculas e minúsculas:** o *ignore case* vale só para letras ASCII (A–Z).
- **Desempenho e memória:** a tabela δ guarda 256 entradas por estado, e o laço de varredura
  é Python puro (da ordem de 10 MB/s).

## Segurança

Não manipule malware real. Use o arquivo EICAR (inofensivo) e scripts simulados. O antivírus
pode apagar arquivos EICAR do disco; nos testes ele é montado em memória.

## Fluxo de trabalho e equipe

A `develop` é a branch de integração. Cada tarefa do projeto (T01 a T12, uma issue cada) é
feita em uma branch própria e entra na `develop` por **pull request**; os resultados de cada
máquina entram em uma branch `resultados-<nome>`.

Equipe: Carlos ([@caddu57](https://github.com/caddu57)), João Barreto
([@JB-2499](https://github.com/JB-2499)) e Ediene.
