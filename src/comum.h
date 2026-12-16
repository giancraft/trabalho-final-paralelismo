/* Código comum às versões serial e OpenMP: núcleo do Mandelbrot e escrita PPM. */
#ifndef COMUM_H
#define COMUM_H

#include <math.h>
#include <stdio.h>
#include <stdlib.h>

/* Região do plano complexo: Re em [-2, 1], Im em [-1.5, 1.5]. */
#define XMIN (-2.0)
#define XMAX (1.0)
#define YMIN (-1.5)
#define YMAX (1.5)

/* Quantas iterações z = z² + c leva até |z| > 2 (ou max_iter, se não escapar). */
static inline int iteracoes(double cr, double ci, int max_iter) {
    double zr = 0.0, zi = 0.0, zr2 = 0.0, zi2 = 0.0;
    int iter = 0;
    while (zr2 + zi2 <= 4.0 && iter < max_iter) {   /* |z|² <= 4  <=>  |z| <= 2 */
        zi = 2.0 * zr * zi + ci;
        zr = zr2 - zi2 + cr;
        zr2 = zr * zr;
        zi2 = zi * zi;
        iter++;
    }
    return iter;
}

/* Salva a imagem em PPM binário (P6). Pixels do conjunto ficam pretos. */
static int salvar_ppm(const char *caminho, const int *img, int w, int h, int max_iter) {
    FILE *f = fopen(caminho, "wb");
    if (!f) { perror(caminho); return -1; }
    fprintf(f, "P6\n%d %d\n255\n", w, h);
    unsigned char *linha = malloc((size_t)w * 3);
    for (int y = 0; y < h; y++) {
        for (int x = 0; x < w; x++) {
            int it = img[(size_t)y * w + x];
            unsigned char *p = &linha[x * 3];
            if (it >= max_iter) { p[0] = p[1] = p[2] = 0; continue; }
            double t = log(1.0 + it) / log(1.0 + max_iter);  /* 0..1, escala log */
            p[0] = (unsigned char)(9.0 * (1 - t) * t * t * t * 255);
            p[1] = (unsigned char)(15.0 * (1 - t) * (1 - t) * t * t * 255);
            p[2] = (unsigned char)(8.5 * (1 - t) * (1 - t) * (1 - t) * t * 255);
        }
        fwrite(linha, 3, (size_t)w, f);
    }
    free(linha);
    return fclose(f);
}

#endif
