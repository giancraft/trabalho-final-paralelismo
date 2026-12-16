#!/usr/bin/env python3
"""Lê resultados/bruto.csv e gera tabelas (resultados/) e gráficos (graficos/).

Uso: python3 scripts/gerar_graficos.py   (da raiz do repositório)
Usa a mediana das repetições. T(1) = versão serial.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
RES, GRAF = RAIZ / "resultados", RAIZ / "graficos"
GRAF.mkdir(exist_ok=True)

# Paleta (skill dataviz, modo claro): cores por identidade, referências em cinza.
AZUL, LARANJA, VERDE_AGUA = "#257de0", "#f47230", "#00b894"
CINZA, TEXTO, TEXTO2, GRADE = "#8a8a8a", "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({
    "figure.figsize": (8, 4.8), "figure.dpi": 150, "font.size": 12,
    "axes.edgecolor": GRADE, "axes.labelcolor": TEXTO2, "axes.titlesize": 14,
    "axes.titleweight": "bold", "axes.titlelocation": "left", "axes.titlecolor": TEXTO,
    "axes.grid": True, "grid.color": GRADE, "grid.linewidth": 0.8,
    "axes.spines.top": False, "axes.spines.right": False,
    "xtick.color": TEXTO2, "ytick.color": TEXTO2, "legend.frameon": False,
    "lines.linewidth": 2, "lines.markersize": 7,
})

df = pd.read_csv(RES / "bruto.csv")
df["tempo"] = df["t_calculo"] + df["t_escrita"]
med = lambda d, *g: d.groupby(list(g), as_index=False)[["tempo", "t_calculo", "t_escrita", "total_iter"]].median()

serial = df[df.experimento == "serial"]
T1 = serial.tempo.median()
FS = serial.t_escrita.median() / T1          # fração serial (escrita do arquivo)
TOTAL_OK = int(serial.total_iter.iloc[0])
P_MAX = int(df.threads.max())


def salvar(fig, nome):
    fig.tight_layout()
    fig.savefig(GRAF / nome, bbox_inches="tight")
    plt.close(fig)


def eixo_threads(ax, ps):
    ax.set_xticks(ps)
    ax.set_xlabel("Threads (P)")


def rotulo_fim(ax, x, y, texto, cor=TEXTO, dy=0):
    ax.annotate(texto, (x, y), xytext=(6, dy), textcoords="offset points", va="center", color=cor, fontsize=11)


# ---------- escala forte: tabela ----------
forte = med(df[df.experimento == "forte"], "schedule", "threads")
forte["speedup"] = T1 / forte.tempo
forte["eficiencia"] = forte.speedup / forte.threads
forte["amdahl"] = 1 / (FS + (1 - FS) / forte.threads)
tab = forte[["schedule", "threads", "tempo", "speedup", "eficiencia", "amdahl"]].round(4)
tab.to_csv(RES / "tabela_escala_forte.csv", index=False)

dyn, sta = forte[forte.schedule == "dynamic_16"], forte[forte.schedule == "static"]
ps = list(dyn.threads)
series = [(dyn, "dynamic,16", AZUL), (sta, "static", LARANJA)]

# tempo
fig, ax = plt.subplots()
for d, nome, cor in series:
    ax.plot(d.threads, d.tempo, "o-", color=cor, label=nome)
ax.axhline(T1, color=CINZA, ls="--", lw=1.2)
ax.text(ps[-1], T1, "serial", color=TEXTO2, va="bottom", ha="right", fontsize=10)
eixo_threads(ax, ps); ax.set_ylabel("Tempo (s)"); ax.set_ylim(bottom=0)
ax.set_title("Threads × tempo (2000×2000, max_iter 1000)"); ax.legend()
salvar(fig, "01_threads_tempo.png")

# speedup
fig, ax = plt.subplots()
for d, nome, cor in series:
    ax.plot(d.threads, d.speedup, "o-", color=cor, label=nome)
eixo_threads(ax, ps); ax.set_ylabel("Speedup S(P) = T(1)/T(P)"); ax.set_ylim(bottom=0)
ax.set_title("Threads × speedup"); ax.legend()
salvar(fig, "02_threads_speedup.png")

# eficiência
fig, ax = plt.subplots()
for d, nome, cor in series:
    ax.plot(d.threads, d.eficiencia * 100, "o-", color=cor, label=nome)
ax.axhline(100, color=CINZA, ls="--", lw=1.2)
eixo_threads(ax, ps); ax.set_ylabel("Eficiência E(P) = S(P)/P (%)"); ax.set_ylim(0, 110)
ax.set_title("Threads × eficiência"); ax.legend()
salvar(fig, "03_threads_eficiencia.png")

# linear × real
fig, ax = plt.subplots()
ax.plot(ps, ps, "--", color=CINZA, label="linear (ideal)")
ax.plot(dyn.threads, dyn.speedup, "o-", color=AZUL, label="real (dynamic,16)")
eixo_threads(ax, ps); ax.set_ylabel("Speedup"); ax.set_ylim(bottom=0)
ax.set_title("Speedup linear × real"); ax.legend()
salvar(fig, "04_speedup_linear_vs_real.png")

# Amdahl
pp = list(range(1, P_MAX + 1))
fig, ax = plt.subplots()
ax.plot(pp, pp, "--", color=CINZA, lw=1.2, label="linear")
ax.plot(pp, [1 / (FS + (1 - FS) / p) for p in pp], ":", color=TEXTO2, label=f"Amdahl (fs = {FS:.3f})")
ax.plot(dyn.threads, dyn.speedup, "o-", color=AZUL, label="real (dynamic,16)")
eixo_threads(ax, ps); ax.set_ylabel("Speedup"); ax.set_ylim(bottom=0)
ax.set_title(f"Lei de Amdahl: limite teórico = 1/fs ≈ {1 / FS:.0f}×"); ax.legend()
salvar(fig, "05_amdahl.png")

# ---------- escala fraca (Gustafson) ----------
fraca = med(df[df.experimento == "fraca"], "threads", "altura")
t_base = fraca.tempo.iloc[0]
fraca["speedup_escalado"] = fraca.threads * t_base / fraca.tempo
fraca["gustafson"] = fraca.threads - FS * (fraca.threads - 1)
fraca["eficiencia_fraca"] = t_base / fraca.tempo
fraca[["threads", "altura", "tempo", "speedup_escalado", "gustafson", "eficiencia_fraca"]].round(4).to_csv(
    RES / "tabela_escala_fraca.csv", index=False)

fig, ax = plt.subplots()
ax.plot(fraca.threads, fraca.tempo, "o-", color=AZUL, label="medido")
ax.axhline(t_base, color=CINZA, ls="--", lw=1.2, label="ideal (constante)")
eixo_threads(ax, list(fraca.threads)); ax.set_ylabel("Tempo (s)"); ax.set_ylim(bottom=0)
ax.set_title("Escala fraca: imagem 2000 × (500·P)"); ax.legend()
salvar(fig, "06_escala_fraca_tempo.png")

fig, ax = plt.subplots()
ax.plot(fraca.threads, fraca.threads, "--", color=CINZA, lw=1.2, label="linear")
ax.plot(fraca.threads, fraca.gustafson, ":", color=TEXTO2, label=f"Gustafson (fs = {FS:.3f})")
ax.plot(fraca.threads, fraca.speedup_escalado, "o-", color=AZUL, label="speedup escalado medido")
eixo_threads(ax, list(fraca.threads)); ax.set_ylabel("Speedup escalado"); ax.set_ylim(bottom=0)
ax.set_title("Lei de Gustafson × escala fraca"); ax.legend()
salvar(fig, "07_gustafson.png")

# ---------- schedules ----------
ORDEM = ["static", "static_1", "dynamic_1", "dynamic_16", "dynamic_64", "guided_1"]
NOMES = {"static": "static", "static_1": "static,1", "dynamic_1": "dynamic,1", "dynamic_16": "dynamic,16",
         "dynamic_64": "dynamic,64", "guided_1": "guided"}
sch = med(df[df.experimento == "schedules"], "schedule").set_index("schedule").loc[ORDEM].reset_index()
sch["speedup"] = T1 / sch.tempo
sch[["schedule", "tempo", "speedup"]].round(4).to_csv(RES / "tabela_schedules.csv", index=False)
fig, ax = plt.subplots()
nomes = [NOMES[s] for s in sch.schedule][::-1]
bars = ax.barh(nomes, sch.tempo[::-1], color=AZUL, height=0.6)
for b, s in zip(bars, sch.speedup[::-1]):
    ax.text(b.get_width(), b.get_y() + b.get_height() / 2, f"  {b.get_width():.3f} s  ({s:.1f}×)",
            va="center", color=TEXTO, fontsize=11)
ax.set_xlabel("Tempo (s), menor é melhor"); ax.grid(axis="y", visible=False)
ax.set_xlim(0, sch.tempo.max() * 1.35)
ax.set_title(f"Schedules com {P_MAX} threads")
salvar(fig, "08_schedules.png")

# ---------- sincronização ----------
ORD_S = ["omp_sem_protecao", "omp_critical", "omp_atomic", "omp_reduction"]
sy = df[df.experimento == "sincronizacao"]
sinc = med(sy, "versao").set_index("versao").loc[ORD_S].reset_index()
sinc["corretas"] = [int((sy[sy.versao == v].total_iter == TOTAL_OK).sum()) for v in ORD_S]
sinc["execucoes"] = [int((sy.versao == v).sum()) for v in ORD_S]
sinc["total_min"] = [int(sy[sy.versao == v].total_iter.min()) for v in ORD_S]
sinc[["versao", "tempo", "total_iter", "total_min", "corretas", "execucoes"]].round(4).to_csv(
    RES / "tabela_sincronizacao.csv", index=False)
fig, ax = plt.subplots()
nomes = ["sem proteção", "critical", "atomic", "reduction"]
bars = ax.bar(nomes, sinc.tempo, color=[CINZA, AZUL, AZUL, AZUL], width=0.6)
for b, ok, n in zip(bars, sinc.corretas, sinc.execucoes):
    txt = f"{b.get_height():.3f} s\n" + ("total correto" if ok == n else f"ERRADO em {n - ok}/{n}")
    ax.text(b.get_x() + b.get_width() / 2, b.get_height(), txt, ha="center", va="bottom", fontsize=10,
            color=TEXTO, fontweight="normal" if ok == n else "bold")
ax.set_ylabel("Tempo (s)"); ax.set_ylim(0, sinc.tempo.max() * 1.3); ax.grid(axis="x", visible=False)
ax.set_title(f"Soma global do total de iterações ({P_MAX} threads)")
salvar(fig, "09_sincronizacao.png")

# ---------- serial × paralelo ----------
omp1 = dyn[dyn.threads == 1].tempo.iloc[0]
ompP = dyn[dyn.threads == P_MAX].tempo.iloc[0]
fig, ax = plt.subplots(figsize=(7, 4.5))
rot = ["serial", "OpenMP\n1 thread", f"OpenMP\n{P_MAX} threads"]
bars = ax.bar(rot, [T1, omp1, ompP], color=[CINZA, AZUL, AZUL], width=0.55)
for b in bars:
    ax.text(b.get_x() + b.get_width() / 2, b.get_height(), f"{b.get_height():.3f} s\n({T1 / b.get_height():.1f}×)",
            ha="center", va="bottom", color=TEXTO, fontsize=11)
ax.set_ylabel("Tempo (s)"); ax.set_ylim(0, T1 * 1.3); ax.grid(axis="x", visible=False)
ax.set_title("Serial × paralelo (dynamic,16)")
salvar(fig, "10_serial_vs_paralelo.png")

# ---------- carga por thread (desbalanceamento) ----------
def por_thread(sched):
    linhas = df[(df.experimento == "schedules") & (df.schedule == sched)].iters_por_thread
    m = pd.DataFrame([list(map(int, s.split(";"))) for s in linhas])
    return m.mean() / 1e6

fig, axs = plt.subplots(1, 2, figsize=(11, 4.2), sharey=True)
for ax, s, cor in [(axs[0], "static", LARANJA), (axs[1], "dynamic_16", AZUL)]:
    v = por_thread(s)
    ax.bar(range(len(v)), v, color=cor, width=0.75)
    ax.axhline(v.mean(), color=CINZA, ls="--", lw=1.2)
    ax.set_title(f"{NOMES[s]}  (máx/média = {v.max() / v.mean():.2f})", fontsize=13)
    ax.set_xlabel("Thread"); ax.set_xticks(range(len(v))); ax.grid(axis="x", visible=False)
axs[0].set_ylabel("Iterações (milhões)")
fig.suptitle("Trabalho feito por cada thread (tracejado = média)", x=0.01, ha="left", fontweight="bold")
salvar(fig, "11_carga_por_thread.png")

# ---------- resumo no terminal + markdown ----------
md = ["| schedule | P | tempo (s) | speedup | eficiência | Amdahl |", "|---|---|---|---|---|---|"]
for r in tab.itertuples():
    md.append(f"| {r.schedule} | {r.threads} | {r.tempo:.3f} | {r.speedup:.2f} | {r.eficiencia * 100:.0f}% | {r.amdahl:.2f} |")
(RES / "tabela_escala_forte.md").write_text("\n".join(md) + "\n")
print(f"T(1) serial = {T1:.4f} s | fs = {FS:.4f} | Amdahl máx = {1 / FS:.1f}")
print(tab.to_string(index=False))
print(sch[["schedule", "tempo", "speedup"]].to_string(index=False))
print(sinc[["versao", "tempo", "total_min", "corretas"]].to_string(index=False))
print(fraca[["threads", "tempo", "speedup_escalado", "gustafson"]].round(3).to_string(index=False))
