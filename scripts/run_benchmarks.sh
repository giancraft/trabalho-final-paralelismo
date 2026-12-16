#!/usr/bin/env bash
# Roda todos os experimentos e grava os CSVs em resultados/.
#   resultados/<experimento>.csv -> versao,schedule,threads,largura,altura,execucao,tempo
#   resultados/bruto.csv         -> saída completa de cada execução (tempos de cálculo/escrita,
#                                   total de iterações, trabalho por thread)
# Uso: scripts/run_benchmarks.sh   (rodar da raiz do repositório, com o PC sem outros programas pesados)
set -euo pipefail
cd "$(dirname "$0")/.."

REP=${REP:-5}                 # repetições por configuração
W=2000; H=2000; IT=1000       # escala forte
WEAK_H=500                    # escala fraca: altura = WEAK_H * threads
THREADS=(1 2 4 6 8 10 12 16)
MAXT=$(nproc)
SCHEDS=("static" "static,1" "dynamic,1" "dynamic,16" "dynamic,64" "guided")
SYNCS=(sem_protecao critical atomic reduction)
PPM=imagens/bench.ppm

gcc -O2 -fopenmp -Wall src/mandelbrot_serial.c -o mandelbrot_serial -lm
gcc -O2 -fopenmp -Wall src/mandelbrot_omp.c -o mandelbrot_omp -lm

mkdir -p resultados
echo "experimento,execucao,versao,schedule,threads,largura,altura,t_calculo,t_escrita,total_iter,iters_por_thread,tempo_por_thread" > resultados/bruto.csv
for e in serial forte fraca schedules sincronizacao; do
  echo "versao,schedule,threads,largura,altura,execucao,tempo" > "resultados/$e.csv"
done

# roda <experimento> <execucao> <comando...>: grava nas duas saídas
roda() {
  local exp=$1 rep=$2; shift 2
  local linha; linha=$("$@")
  echo "$exp,$rep,$linha" >> resultados/bruto.csv
  # tempo total = cálculo + escrita
  echo "$linha" | awk -F, -v r="$rep" '{printf "%s,%s,%s,%s,%s,%s,%.6f\n",$1,$2,$3,$4,$5,r,$6+$7}' >> "resultados/$exp.csv"
  echo "[$exp #$rep] $(echo "$linha" | cut -d, -f1-7)"
}

for r in $(seq "$REP"); do
  # 1) serial (referência T(1))
  roda serial "$r" ./mandelbrot_serial $W $H $IT 1 $PPM

  # 2) escala forte (Amdahl): problema fixo, mais threads. dynamic,16 e static para comparar.
  for s in "dynamic,16" "static"; do
    for t in "${THREADS[@]}"; do
      [ "$t" -le "$MAXT" ] || continue
      OMP_SCHEDULE=$s roda forte "$r" ./mandelbrot_omp $W $H $IT "$t" reduction $PPM
    done
  done

  # 3) escala fraca (Gustafson): altura cresce junto com as threads
  for t in "${THREADS[@]}"; do
    [ "$t" -le "$MAXT" ] || continue
    OMP_SCHEDULE="dynamic,16" roda fraca "$r" ./mandelbrot_omp $W $((WEAK_H * t)) $IT "$t" reduction $PPM
  done

  # 4) schedules com o máximo de threads
  for s in "${SCHEDS[@]}"; do
    OMP_SCHEDULE=$s roda schedules "$r" ./mandelbrot_omp $W $H $IT "$MAXT" reduction $PPM
  done

  # 5) sincronização com o máximo de threads
  for m in "${SYNCS[@]}"; do
    OMP_SCHEDULE="dynamic,16" roda sincronizacao "$r" ./mandelbrot_omp $W $H $IT "$MAXT" "$m" $PPM
  done
done

# imagem final em PNG para a apresentação
./mandelbrot_omp $W $H $IT "$MAXT" reduction imagens/mandelbrot.ppm > /dev/null
command -v magick > /dev/null && magick imagens/mandelbrot.ppm -resize 1000x1000 imagens/mandelbrot.png
rm -f $PPM
echo "Pronto: resultados/*.csv"
