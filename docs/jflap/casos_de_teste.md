# Casos de teste para a T09 (JFLAP)

Padroes: he, she, his, hers. Alfabeto: h, e, s, i, r, x (x = qualquer outro simbolo).

No JFLAP: abra o `.jff`, va em **Input → Multiple Run**, cole as entradas da coluna *Entrada* e compare *Accept/Reject* e o caminho de estados com as colunas abaixo. Entrada vazia = deixe a linha em branco.

## 1. `afd_pequeno.jff` (detector: aceita se a entrada TERMINA em um padrao)

| Entrada | Esperado | Caminho de estados (do codigo) |
|---|---|---|
| `(vazia)` | Reject | q0 |
| `x` | Reject | q0 → q0 |
| `h` | Reject | q0 → q1 |
| `he` | Accept | q0 → q1 → q2 |
| `hi` | Reject | q0 → q1 → q6 |
| `his` | Accept | q0 → q1 → q6 → q7 |
| `she` | Accept | q0 → q3 → q4 → q5 |
| `hers` | Accept | q0 → q1 → q2 → q8 → q9 |
| `xshers` | Accept | q0 → q0 → q3 → q4 → q5 → q8 → q9 |
| `hershe` | Accept | q0 → q1 → q2 → q8 → q9 → q4 → q5 |
| `hish` | Reject | q0 → q1 → q6 → q7 → q4 |
| `shes` | Reject | q0 → q3 → q4 → q5 → q3 |
| `xxxx` | Reject | q0 → q0 → q0 → q0 → q0 |
| `hisxhe` | Accept | q0 → q1 → q6 → q7 → q0 → q1 → q2 |
| `hhhers` | Accept | q0 → q1 → q1 → q1 → q2 → q8 → q9 |

## 2. `afd_pequeno_contem.jff` (linguagem: aceita se a entrada CONTEM um padrao)

Os estados finais do detector viram um unico estado absorvente de aceitacao (q10). Linguagem: L = Σ* (he | she | his | hers) Σ*.

| Entrada | Esperado | Caminho de estados (do codigo) |
|---|---|---|
| `(vazia)` | Reject | q0 |
| `x` | Reject | q0 → q0 |
| `h` | Reject | q0 → q1 |
| `he` | Accept | q0 → q1 → q10 |
| `hi` | Reject | q0 → q1 → q6 |
| `his` | Accept | q0 → q1 → q6 → q10 |
| `she` | Accept | q0 → q3 → q4 → q10 |
| `hers` | Accept | q0 → q1 → q10 → q10 → q10 |
| `xshers` | Accept | q0 → q0 → q3 → q4 → q10 → q10 → q10 |
| `hershe` | Accept | q0 → q1 → q10 → q10 → q10 → q10 → q10 |
| `hish` | Accept | q0 → q1 → q6 → q10 → q10 |
| `shes` | Accept | q0 → q3 → q4 → q10 → q10 |
| `xxxx` | Reject | q0 → q0 → q0 → q0 → q0 |
| `hisxhe` | Accept | q0 → q1 → q6 → q10 → q10 → q10 → q10 |
| `hhhers` | Accept | q0 → q1 → q1 → q1 → q10 → q10 → q10 |
