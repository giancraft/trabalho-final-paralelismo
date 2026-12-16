/*
 * Mandelbrot - versão SERIAL (referência T(1)).
 * Uso: ./mandelbrot_serial largura altura max_iter [threads(ignorado)] [saida.ppm]
 * Saída (CSV): versao,schedule,threads,largura,altura,t_calculo,t_escrita,total_iter
 * Compilar: gcc -O2 -fopenmp src/mandelbrot_serial.c -o mandelbrot_serial -lm
 * (-fopenmp só para usar omp_get_wtime(); não há nenhuma diretiva paralela aqui.)
 */
#include <omp.h>
#include "comum.h"

int main(int argc, char **argv) {
    if (argc < 4) {
        fprintf(stderr, "uso: %s largura altura max_iter [threads] [saida.ppm]\n", argv[0]);
        return 1;
    }
    int w = atoi(argv[1]), h = atoi(argv[2]), max_iter = atoi(argv[3]);
    const char *saida = argc > 5 ? argv[5] : "imagens/mandelbrot_serial.ppm";
    if (w <= 0 || h <= 0 || max_iter <= 0) { fprintf(stderr, "parametros invalidos\n"); return 1; }

    int *img = malloc((size_t)w * h * sizeof(int));
    if (!img) { perror("malloc"); return 1; }
    long long total = 0;

    double t0 = omp_get_wtime();
    for (int y = 0; y < h; y++) {
        double ci = YMIN + y * (YMAX - YMIN) / h;
        for (int x = 0; x < w; x++) {
            double cr = XMIN + x * (XMAX - XMIN) / w;
            int iter = iteracoes(cr, ci, max_iter);
            img[(size_t)y * w + x] = iter;
            total += iter;
        }
    }
    double t1 = omp_get_wtime();
    if (salvar_ppm(saida, img, w, h, max_iter) != 0) return 1;
    double t2 = omp_get_wtime();

    printf("serial,-,1,%d,%d,%.6f,%.6f,%lld\n", w, h, t1 - t0, t2 - t1, total);
    free(img);
    return 0;
}
