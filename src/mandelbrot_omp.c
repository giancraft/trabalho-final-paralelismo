/*
 * Mandelbrot - versão PARALELA com OpenMP.
 * Uso: ./mandelbrot_omp largura altura max_iter [threads] [modo_sync] [saida.ppm]
 *   threads   : 0 ou omitido = usa OMP_NUM_THREADS
 *   modo_sync : reduction (padrão) | critical | atomic | sem_protecao
 *   schedule  : escolhido em tempo de execução pela variável OMP_SCHEDULE
 *               (static, "static,1", "dynamic,16", guided, ...)
 * Saída (CSV):
 *   versao,schedule,threads,largura,altura,t_calculo,t_escrita,total_iter,iters_por_thread,tempo_por_thread
 *   (as duas últimas colunas são listas separadas por ';', só preenchidas no modo reduction)
 * Compilar: gcc -O2 -fopenmp src/mandelbrot_omp.c -o mandelbrot_omp -lm
 */
#include <omp.h>
#include <string.h>
#include "comum.h"

#define PAD 8  /* espaçamento entre contadores por thread, evita falso compartilhamento */

int main(int argc, char **argv) {
    if (argc < 4) {
        fprintf(stderr, "uso: %s largura altura max_iter [threads] [modo_sync] [saida.ppm]\n", argv[0]);
        return 1;
    }
    int w = atoi(argv[1]), h = atoi(argv[2]), max_iter = atoi(argv[3]);
    int threads = argc > 4 ? atoi(argv[4]) : 0;
    const char *modo = argc > 5 ? argv[5] : "reduction";
    const char *saida = argc > 6 ? argv[6] : "imagens/mandelbrot_omp.ppm";
    if (w <= 0 || h <= 0 || max_iter <= 0) { fprintf(stderr, "parametros invalidos\n"); return 1; }
    if (threads > 0) omp_set_num_threads(threads);
    threads = omp_get_max_threads();

    /* Nome do schedule ativo (vindo de OMP_SCHEDULE), para registrar no CSV. */
    omp_sched_t tipo; int chunk;
    omp_get_schedule(&tipo, &chunk);
    const char *nomes[] = {"?", "static", "dynamic", "guided", "auto"};
    char sched[32];
    int k = (int)tipo & 0x7fffffff;  /* tira o bit de modificador monotonic */
    if (chunk > 0 && !(k == 1 && getenv("OMP_SCHEDULE") && !strchr(getenv("OMP_SCHEDULE"), ',')))
        snprintf(sched, sizeof sched, "%s_%d", nomes[k <= 4 ? k : 0], chunk);
    else
        snprintf(sched, sizeof sched, "%s", nomes[k <= 4 ? k : 0]);

    int *img = malloc((size_t)w * h * sizeof(int));
    long long *it_thr = calloc((size_t)threads * PAD, sizeof(long long));
    double *t_thr = calloc((size_t)threads * PAD, sizeof(double));
    if (!img || !it_thr || !t_thr) { perror("malloc"); return 1; }

    long long total = 0;
    int x, y, iter;
    double cr, ci;
    double t0 = omp_get_wtime();

    if (strcmp(modo, "reduction") == 0) {
        /* Versão principal: cada thread soma numa cópia privada de total; o OpenMP junta no fim.
         * Também mede quanto trabalho (iterações) e tempo cada thread recebeu. */
        #pragma omp parallel for schedule(runtime) private(x, y, iter, cr, ci) \
                shared(img, it_thr, t_thr) reduction(+:total)
        for (y = 0; y < h; y++) {
            double inicio = omp_get_wtime();
            long long soma = 0;
            ci = YMIN + y * (YMAX - YMIN) / h;
            for (x = 0; x < w; x++) {
                cr = XMIN + x * (XMAX - XMIN) / w;
                iter = iteracoes(cr, ci, max_iter);
                img[(size_t)y * w + x] = iter;
                soma += iter;
            }
            int tid = omp_get_thread_num();
            it_thr[tid * PAD] += soma;
            t_thr[tid * PAD] += omp_get_wtime() - inicio;
            total += soma;
        }
    } else if (strcmp(modo, "critical") == 0) {
        /* Cada pixel entra numa seção crítica: correto, mas serializa a atualização. */
        #pragma omp parallel for schedule(runtime) private(x, y, iter, cr, ci) shared(img, total)
        for (y = 0; y < h; y++) {
            ci = YMIN + y * (YMAX - YMIN) / h;
            for (x = 0; x < w; x++) {
                cr = XMIN + x * (XMAX - XMIN) / w;
                iter = iteracoes(cr, ci, max_iter);
                img[(size_t)y * w + x] = iter;
                #pragma omp critical
                total += iter;
            }
        }
    } else if (strcmp(modo, "atomic") == 0) {
        /* Atualização atômica por pixel: correto e mais leve que critical. */
        #pragma omp parallel for schedule(runtime) private(x, y, iter, cr, ci) shared(img, total)
        for (y = 0; y < h; y++) {
            ci = YMIN + y * (YMAX - YMIN) / h;
            for (x = 0; x < w; x++) {
                cr = XMIN + x * (XMAX - XMIN) / w;
                iter = iteracoes(cr, ci, max_iter);
                img[(size_t)y * w + x] = iter;
                #pragma omp atomic
                total += iter;
            }
        }
    } else if (strcmp(modo, "sem_protecao") == 0) {
        /* ERRADO DE PROPÓSITO: condição de corrida em total (ler-somar-escrever sem proteção).
         * volatile impede o compilador de guardar total num registrador,
         * deixando a corrida acontecer a cada pixel, como no código "ingênuo". */
        volatile long long *ptotal = &total;
        #pragma omp parallel for schedule(runtime) private(x, y, iter, cr, ci) shared(img, ptotal)
        for (y = 0; y < h; y++) {
            ci = YMIN + y * (YMAX - YMIN) / h;
            for (x = 0; x < w; x++) {
                cr = XMIN + x * (XMAX - XMIN) / w;
                iter = iteracoes(cr, ci, max_iter);
                img[(size_t)y * w + x] = iter;
                *ptotal += iter;
            }
        }
    } else {
        fprintf(stderr, "modo_sync invalido: %s\n", modo);
        return 1;
    }

    double t1 = omp_get_wtime();
    if (salvar_ppm(saida, img, w, h, max_iter) != 0) return 1;  /* parte serial */
    double t2 = omp_get_wtime();

    printf("omp_%s,%s,%d,%d,%d,%.6f,%.6f,%lld,", modo, sched, threads, w, h, t1 - t0, t2 - t1, total);
    for (int t = 0; t < threads; t++) printf("%s%lld", t ? ";" : "", it_thr[t * PAD]);
    printf(",");
    for (int t = 0; t < threads; t++) printf("%s%.6f", t ? ";" : "", t_thr[t * PAD]);
    printf("\n");

    free(img); free(it_thr); free(t_thr);
    return 0;
}
