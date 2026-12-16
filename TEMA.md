# Tema do Trabalho Final

**Paralelização do cálculo do Fractal de Mandelbrot com OpenMP e análise de balanceamento de carga**

*(Texto para colar nos comentários gerais da atividade, para aprovação do professor.)*

O trabalho vai paralelizar com OpenMP a geração de uma imagem do Fractal de Mandelbrot. Cada pixel
corresponde a um número complexo `c`, e a iteração `z = z² + c` é repetida até `|z| > 2` ou até um
limite de iterações. Os pixels são independentes entre si, então o problema é fácil de paralelizar.
Por outro lado, o custo varia muito de um pixel para outro: pontos dentro do conjunto chegam ao limite
de iterações, enquanto pontos de fora escapam logo. Por isso a carga fica desbalanceada, e o problema
serve bem para estudar as estratégias de escalonamento.

O que será feito:

- uma versão serial de referência e uma versão paralela com `#pragma omp parallel for` e escopo de
  variáveis (`private`/`shared`), cobrindo as Aulas 02 e 03;
- comparação de escalonamentos (`static`, `static,1`, `dynamic` com vários chunks, `guided`) e medição
  do trabalho feito por thread para mostrar o desbalanceamento (Aula 04);
- uma estatística global (total de iterações) calculada sem proteção, para mostrar a condição de
  corrida, e depois com `critical`, `atomic` e `reduction` (Aula 05);
- avaliação de desempenho com escala forte e fraca, tempo, speedup e eficiência, e comparação com as
  leis de Amdahl e Gustafson (Aula 06).

Entregas: código em C, scripts de medição e de geração de gráficos, resultados em CSV, gráficos e uma
apresentação, tudo no GitHub.
