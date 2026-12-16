# Paralelização do Fractal de Mandelbrot com OpenMP

Trabalho final de **Programação Concorrente e Paralela**: paralelização do cálculo do Fractal de
Mandelbrot com OpenMP e análise de balanceamento de carga, sincronização e desempenho (Aulas 02 a 06).
O tema e a justificativa estão em [TEMA.md](TEMA.md). A apresentação está em
[apresentacao/apresentacao.pptx](apresentacao/apresentacao.pptx).

![Fractal gerado](imagens/mandelbrot.png)

## Estrutura

```
src/           mandelbrot_serial.c (referência T(1)), mandelbrot_omp.c (OpenMP), comum.h (núcleo + PPM)
scripts/       run_benchmarks.sh (medições), gerar_graficos.py (tabelas e gráficos)
resultados/    CSVs com os tempos e tabelas de speedup/eficiência
graficos/      PNGs dos gráficos
imagens/       fractal gerado
apresentacao/  apresentacao.pptx
```

## Compilar e rodar

```bash
gcc -O2 -fopenmp src/mandelbrot_serial.c -o mandelbrot_serial -lm
gcc -O2 -fopenmp src/mandelbrot_omp.c -o mandelbrot_omp -lm

./mandelbrot_serial 2000 2000 1000
OMP_SCHEDULE="dynamic,16" OMP_NUM_THREADS=8 ./mandelbrot_omp 2000 2000 1000
```

`mandelbrot_omp largura altura max_iter [threads] [modo_sync] [saida.ppm]`

- `threads`: 0 ou omitido usa `OMP_NUM_THREADS`
- `modo_sync`: `reduction` (padrão), `critical`, `atomic` ou `sem_protecao` (condição de corrida proposital)
- schedule: escolhido por `OMP_SCHEDULE` (`static`, `static,1`, `dynamic,16`, `guided`...), graças ao `schedule(runtime)`

Os dois programas imprimem uma linha CSV com tempo de cálculo, tempo de escrita do PPM e total de iterações.
A versão OpenMP também imprime as iterações e o tempo de cada thread.

## Reproduzir os resultados

```bash
scripts/run_benchmarks.sh            # 5 repetições de cada experimento -> resultados/*.csv (~2 min)
python3 scripts/gerar_graficos.py    # tabelas (resultados/tabela_*.csv) e gráficos (graficos/*.png); requer pandas e matplotlib
```

Formato de `resultados/<experimento>.csv`: `versao,schedule,threads,largura,altura,execucao,tempo`
(tempo = cálculo + escrita). `resultados/bruto.csv` guarda a saída completa de cada execução.

## Máquina usada

| | |
|---|---|
| Processador | Intel Core i5-13450HX: 10 núcleos físicos (6 P-cores com Hyper-Threading + 4 E-cores), 16 threads lógicas |
| Memória | 7,4 GiB |
| Sistema | CachyOS Linux (kernel 7.3) |
| Compilador | GCC 16.2.1, `-O2 -fopenmp` |

## Resultados principais

Imagem de 2000×2000 com `max_iter` = 1000, mediana de 5 execuções. T(1) serial = 1,653 s.
A fração serial medida (escrita do PPM) é fs = 2,4%.

| Experimento | Resultado |
|---|---|
| Escala forte, `dynamic,16`, 16 threads | 0,177 s, speedup **9,4×**, eficiência 58% (Amdahl prevê 11,8×) |
| Escala forte, `static`, 16 threads | 0,373 s, speedup 4,4×: desbalanceamento (a thread mais carregada faz ~3× a média) |
| Melhor schedule (16 threads) | `dynamic,1`: 0,172 s, **9,6×** |
| Sincronização (16 threads) | `sem_protecao` errou o total nas 5 execuções; `critical` 0,440 s; `atomic` 0,191 s; `reduction` 0,194 s |
| Escala fraca (altura 500·P) | tempo quase constante até 6 threads; com 16, speedup escalado de 11,6× (Gustafson prevê 15,6×) |

Tabela completa: [resultados/tabela_escala_forte.md](resultados/tabela_escala_forte.md).

O speedup é **sublinear**. Os motivos são a fração serial da escrita do arquivo e o processador híbrido:
acima de 6 threads entram os E-cores, que são mais lentos, e acima de 10 as threads passam a dividir
núcleos pelo Hyper-Threading.
