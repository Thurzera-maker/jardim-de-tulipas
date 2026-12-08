"""
  Jardim de Tulipas  ✿
  --------------------------------------------------------------
  Um show de tulipas, sem precisar clicar em nada:

   1. O céu acende devagar e o chão aparece
   2. As tulipas nascem: o caule sobe, as folhas se abrem
   3. Os botões desabrocham pétala por pétala
   4. O vento passa em rajadas e tudo balança junto
   5. Pétalas se soltam e caem rodopiando
   6. O dia passa rápido: manhã, tarde, pôr do sol, noite com
      estrelas e vaga-lumes
   7. De madrugada vem a ventania e arranca todas as flores
   8. Tudo apaga: tela preta
   9. Do zero nasce a Árvore da Vida, preta embaixo e azul-bebê
      no topo, crescendo galho por galho na sua frente
  10. Quando ela termina, uma onda de luz sai da árvore e faz
      as tulipas renascerem, agora todas brancas

  Feito com Python turtle (desenhando direto no canvas da janela
  do turtle, que é o que deixa tudo liso a 120 fps).

  Como rodar:  python jardim_de_tulipas.py
"""

import turtle
import tkinter
import math
import random
import time

# ================================================================
#  AJUSTES
# ================================================================
QTD_TULIPAS = 9        # quantas tulipas no jardim
DURACAO_DIA = 30.0     # segundos do dia inteiro (manhã -> noite). menor = mais rápido
VENTO = 1.0            # 0.5 = brisa fraca, 2.0 = ventania
FPS = 120
MOSTRAR_FPS = False
W, H = 1120, 730

# ================================================================
#  Tela
# ================================================================
screen = turtle.Screen()
screen.setup(W, H)
screen.title("✿")
screen.bgcolor("#10131f")
screen.tracer(0)
cv = screen.getcanvas()

random.seed()

# ================================================================
#  Utilidades
# ================================================================
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def mix(c1, c2, t):
    t = clamp(t)
    return (c1[0] + (c2[0] - c1[0]) * t, c1[1] + (c2[1] - c1[1]) * t, c1[2] + (c2[2] - c1[2]) * t)


def hexc(c):
    # arredonda a cor: muda menos vezes, o Tk trabalha menos e o fps segura
    return "#%02x%02x%02x" % (int(clamp(c[0], 0, 252)) & 0xFC,
                              int(clamp(c[1], 0, 252)) & 0xFC,
                              int(clamp(c[2], 0, 252)) & 0xFC)


def suave(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


def ease(t):
    t = clamp(t)
    return 1 - (1 - t) ** 3


def janela(t, a, b, c, d):
    """0 antes de a, sobe até 1 em b, fica em 1 até c, volta a 0 em d"""
    if t <= a or t >= d:
        return 0.0
    if t < b:
        return suave((t - a) / (b - a))
    if t <= c:
        return 1.0
    return 1 - suave((t - c) / (d - c))


# cache: só manda pro Tk o que mudou (é isso que segura os 120 fps)
_cor, _pos, _estado = {}, {}, {}


def pintar(item, c):
    if _cor.get(item) != c:
        _cor[item] = c
        cv.itemconfigure(item, fill=c)


def mover(item, pts):
    k = tuple(round(v) for p in pts for v in p)
    if _pos.get(item) != k:
        _pos[item] = k
        cv.coords(item, *[c for x, y in pts for c in (x, -y)])


def circulo(item, x, y, r):
    k = (round(x), round(y), round(r * 2))
    if _pos.get(item) != k:
        _pos[item] = k
        cv.coords(item, x - r, -y - r, x + r, -y + r)


def mostrar(item, sim):
    if _estado.get(item) != sim:
        _estado[item] = sim
        cv.itemconfigure(item, state="normal" if sim else "hidden")


def nova_forma(visivel=True):
    item = cv.create_polygon(0, 0, 0, 0, 0, 0, fill="#10131f", outline="")
    mostrar(item, visivel)
    return item


def nova_linha(largura, visivel=True):
    item = cv.create_line(0, 0, 0, 0, fill="#10131f", width=largura, capstyle="round", joinstyle="round")
    mostrar(item, visivel)
    return item


def novo_circulo(visivel=True):
    item = cv.create_oval(0, 0, 0, 0, fill="#10131f", outline="")
    mostrar(item, visivel)
    return item


def girar(px, py, ang):
    c, s = math.cos(ang), math.sin(ang)
    return px * c - py * s, px * s + py * c


def bezier(p0, p1, p2, t):
    u = 1 - t
    return (u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0],
            u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1])


# ================================================================
#  Cores do dia (manhã, dia, dourado, noite)
# ================================================================
CEU = [
    (0.00, ((58, 52, 100), (186, 124, 152), (255, 198, 154))),   # amanhecer
    (0.26, ((88, 150, 214), (168, 204, 236), (232, 240, 226))),  # dia
    (0.56, ((92, 96, 170), (238, 152, 108), (255, 206, 150))),   # dourado
    (0.74, ((26, 28, 66), (74, 54, 104), (168, 96, 112))),       # crepúsculo
    (0.86, ((8, 10, 30), (16, 18, 48), (34, 30, 60))),           # noite
    (1.00, ((58, 52, 100), (186, 124, 152), (255, 198, 154))),   # volta pro amanhecer
]


def ceu_em(fase):
    for i in range(len(CEU) - 1):
        f0, c0 = CEU[i]
        f1, c1 = CEU[i + 1]
        if f0 <= fase <= f1:
            k = suave((fase - f0) / (f1 - f0))
            return tuple(mix(a, b, k) for a, b in zip(c0, c1))
    return CEU[0][1]


def cor_ceu(topo, meio, baixo, y):
    """y vai de +H/2 (topo) até -H/2 (baixo)"""
    p = clamp((H / 2 - y) / H)
    return mix(topo, meio, p / 0.55) if p < 0.55 else mix(meio, baixo, (p - 0.55) / 0.45)


def escuridao(fase):
    """0 = dia claro, 1 = noite fechada"""
    return clamp((fase - 0.6) / 0.24) * clamp((1.02 - fase) / 0.1)


# ================================================================
#  Céu: faixas de degradê + sol/lua + estrelas
# ================================================================
FAIXAS = 44
faixas = []
for i in range(FAIXAS):
    y1 = H / 2 - i * H / FAIXAS
    y2 = y1 - H / FAIXAS - 1
    item = cv.create_rectangle(-W, -y1, W, -y2, fill="#10131f", outline="")
    faixas.append((item, (y1 + y2) / 2))

astro_brilho = [novo_circulo() for _ in range(5)]
astro = novo_circulo()
astro_sombra = novo_circulo()

estrelas = []
for _ in range(150):
    estrelas.append(dict(item=novo_circulo(False),
                         x=random.uniform(-W / 2, W / 2), y=random.uniform(-40, H / 2),
                         r=random.choice([0.7, 0.9, 1.1, 1.4]),
                         fase=random.uniform(0, 6.28), vel=random.uniform(.6, 2.2)))

# nuvens simples (várias bolhas juntas)
nuvens = []
for _ in range(7):
    bolhas = [novo_circulo() for _ in range(random.randint(4, 6))]
    nuvens.append(dict(itens=bolhas, x=random.uniform(-W / 2, W / 2),
                       y=random.uniform(90, H / 2 - 40), esc=random.uniform(.7, 1.5),
                       vel=random.uniform(3, 9),
                       forma=[(random.uniform(-1, 1), random.uniform(-.25, .3), random.uniform(.5, 1))
                              for _ in range(6)]))

# ================================================================
#  Chão e grama
# ================================================================
CHAO_Y = -H / 2 + 165
chao_faixas = []
for i in range(26):
    y1 = CHAO_Y + 24 - i * (CHAO_Y + H / 2 + 24) / 26
    y2 = y1 - (CHAO_Y + H / 2 + 24) / 26 - 1
    item = cv.create_rectangle(-W, -y1, W, -y2, fill="#10131f", outline="")
    chao_faixas.append((item, (y1 + y2) / 2))

morro = nova_forma()

grama = []
for _ in range(120):
    x = random.uniform(-W / 2 - 20, W / 2 + 20)
    base = CHAO_Y + random.uniform(-70, 30)
    grama.append(dict(item=nova_linha(random.choice([1, 1, 2])),
                      x=x, y=base, alt=random.uniform(16, 46),
                      curva=random.uniform(-.5, .5), fase=random.uniform(0, 6.28),
                      tom=random.uniform(.6, 1.15)))

# ================================================================
#  Tulipas
# ================================================================
PALETA = [
    ((238, 74, 104), (176, 34, 74)),     # rosa forte
    ((250, 138, 160), (206, 82, 118)),   # rosa claro
    ((252, 196, 86), (214, 138, 46)),    # amarelo
    ((240, 240, 246), (198, 190, 212)),  # branca
    ((196, 108, 226), (138, 66, 178)),   # lilás
    ((242, 96, 66), (190, 56, 42)),      # laranja
]

N_PETALA = 14


def forma_petala(largura, altura, abertura):
    """pétala de tulipa: barriga embaixo, ponta fina em cima, curva pra fora ao abrir"""
    def meia(sinal):
        saida = []
        for i in range(N_PETALA + 1):
            s = i / N_PETALA
            w = largura * math.sin(math.pi * min(1, s * .92) ** .8) ** .62 * (1 - .62 * s ** 2.4)
            curva = (abertura * .34 - .10) * altura * s ** 1.7
            saida.append((sinal * w + curva, altura * s))
        return saida
    return meia(1) + meia(-1)[::-1]


def forma_folha(comp, larg, curva, lado):
    pts = []
    for i in range(13):
        s = i / 12
        x = lado * (s * comp * .55 + curva * comp * .45 * s * s)
        y = s * comp
        w = larg * math.sin(math.pi * s) ** .8
        pts.append((x + w * .25 * lado, y - w * .45))
    for i in range(12, -1, -1):
        s = i / 12
        x = lado * (s * comp * .55 + curva * comp * .45 * s * s)
        y = s * comp
        w = larg * math.sin(math.pi * s) ** .8
        pts.append((x - w * .25 * lado, y + w * .45))
    return pts


tulipas = []
for i in range(QTD_TULIPAS):
    clara, escura = random.choice(PALETA)
    x = -W / 2 + 90 + i * (W - 180) / max(1, QTD_TULIPAS - 1) + random.uniform(-26, 26)
    prof = random.uniform(0, 1)          # 0 = perto (grande), 1 = longe (pequena)
    esc = 1.15 - .42 * prof
    tulipas.append(dict(
        x=x, y=CHAO_Y + 8 - prof * 58, esc=esc, prof=prof,
        alt=random.uniform(150, 215) * esc,
        clara=clara, escura=escura,
        nasce=.8 + i * .32 + random.uniform(0, .3),
        abre=None,
        fase=random.uniform(0, 6.28), vel=random.uniform(.8, 1.25),
        arrancada=None, morte=0.0,
        caule=nova_linha(max(2, int(4 * esc))),
        folhas=[nova_forma(), nova_forma()],
        petalas_tras=[nova_forma() for _ in range(3)],
        petalas_frente=[nova_forma() for _ in range(3)],
        miolo=novo_circulo(),
        perdidas=set(),
    ))
tulipas.sort(key=lambda t: -t["prof"])   # as de trás primeiro

# ================================================================
#  Pétalas caindo, pólen e vaga-lumes
# ================================================================
petalas_caindo = [dict(item=nova_forma(False), vivo=False) for _ in range(46)]
polen = [dict(item=novo_circulo(False), x=0, y=0, vivo=False) for _ in range(44)]
vagalumes = []
for _ in range(34):
    vagalumes.append(dict(item=novo_circulo(False), brilho=novo_circulo(False),
                          x=random.uniform(-W / 2, W / 2), y=random.uniform(-H / 2 + 40, 120),
                          fase=random.uniform(0, 6.28), vel=random.uniform(.5, 1.4),
                          dx=random.uniform(-16, 16), dy=random.uniform(-8, 8)))

# borboletas
borboletas = []
for _ in range(2):
    borboletas.append(dict(asa1=nova_forma(False), asa2=nova_forma(False), corpo=nova_linha(2, False),
                           ativa=False, nasc=-99))

# ================================================================
#  A Árvore da Vida (nasce depois da ventania)
# ================================================================
ARV_X, ARV_Y = 0.0, CHAO_Y - 4
galhos, folhas_arv = [], []


def gerar_galho(x, y, ang, comp, esp, nivel, t0):
    if len(galhos) > 820:
        return
    x2 = x + math.cos(ang) * comp
    y2 = y + math.sin(ang) * comp
    dur = .42 + comp / 210
    galhos.append(dict(x0=x, y0=y, x1=x2, y1=y2, t0=t0, dur=dur,
                       ymed=(y + y2) / 2, item=nova_linha(max(1, round(esp)), False)))
    if nivel <= 0 or comp < 14:
        for _ in range(random.randint(1, 3)):
            folhas_arv.append(dict(x=x2 + random.uniform(-7, 7), y=y2 + random.uniform(-7, 7),
                                   t0=t0 + dur, r=random.uniform(1.5, 3.2),
                                   fase=random.uniform(0, 6.28), item=novo_circulo(False)))
        return
    for i in range(2 if random.random() < .76 else 3):
        lado = 1 if i % 2 == 0 else -1
        desvio = lado * random.uniform(.24, .58) + random.uniform(-.1, .1)
        gerar_galho(x2, y2, ang + desvio, comp * random.uniform(.64, .79),
                    esp * .68, nivel - 1, t0 + dur * .86)


gerar_galho(ARV_X, ARV_Y, math.pi / 2, 108, 15, 8, 0.0)
_fim_galhos = max(g["t0"] + g["dur"] for g in galhos)
_alto = max(g["y1"] for g in galhos) - ARV_Y
for g in galhos:
    k = clamp((g["ymed"] - ARV_Y) / _alto) ** 2.1
    g["cor"] = hexc(mix((4, 5, 9), (170, 218, 255), k))
for f in folhas_arv:
    f["k"] = clamp((f["y"] - ARV_Y) / _alto) ** .8
onda_luz = cv.create_oval(0, 0, 0, 0, outline="#bfe4ff", width=2, fill="")
cv.itemconfigure(onda_luz, state="hidden")

txt_fps = cv.create_text(W / 2 - 46, -H / 2 + 22, text="", fill="#5a6070", font=("Arial", 9))

T_VENTANIA = DURACAO_DIA * .80          # a ventania começa de madrugada
T_APAGAR = T_VENTANIA + 5.5             # tudo apaga
T_ARVORE = T_APAGAR + 3.5               # a árvore começa a nascer
DUR_ARVORE = 10.0
T_REVIVE = T_ARVORE + DUR_ARVORE + 1.0  # a árvore revive as tulipas
for _g in galhos:                       # encaixa o crescimento em DUR_ARVORE
    _g["t0"] *= DUR_ARVORE / _fim_galhos
    _g["dur"] *= DUR_ARVORE / _fim_galhos
for _f in folhas_arv:
    _f["t0"] *= DUR_ARVORE / _fim_galhos

BRANCA = ((248, 250, 255), (198, 212, 238))

inicio = time.perf_counter()
E = dict(ultimo=0.0, prox_rajada=6.0, rajada=0.0, prox_petala=9.0, prox_borboleta=14.0, quadro=0,
         ventania=0.0, reviveu=False)


def vento_em(t, y):
    """balanço geral: brisa + rajadas"""
    brisa = math.sin(t * .8) * .35 + math.sin(t * 1.63 + 1.1) * .22
    furia = E["ventania"] * (1.4 + .7 * math.sin(t * 5.3) + .4 * math.sin(t * 9.1 + 2))
    return (brisa + E["rajada"] + furia) * VENTO * (0.6 + 0.4 * clamp((y + H / 2) / H))


def soltar_petala(tul, idx, t):
    for p in petalas_caindo:
        if not p["vivo"]:
            topo = tul["y"] + tul["alt"]
            p.update(vivo=True, nasc=t, x=tul["x"] + random.uniform(-10, 10) * tul["esc"],
                     y=topo + random.uniform(-8, 8),
                     vx=random.uniform(-14, 14), vy=random.uniform(-6, 12),
                     giro=random.uniform(-3.4, 3.4), ang=random.uniform(0, 6.28),
                     esc=tul["esc"] * random.uniform(.8, 1.05),
                     clara=tul["clara"], escura=tul["escura"],
                     fase=random.uniform(0, 6.28))
            tul["perdidas"].add(idx)
            return


def soltar_polen(x, y, t):
    for p in polen:
        if not p["vivo"]:
            p.update(vivo=True, nasc=t, x=x, y=y, vida=random.uniform(6, 13),
                     vx=random.uniform(-6, 6), vy=random.uniform(4, 16),
                     r=random.uniform(.7, 1.7), fase=random.uniform(0, 6.28))
            return


# ================================================================
#  Um quadro
# ================================================================
def quadro(t):
    E["quadro"] += 1
    dt = clamp(t - E["ultimo"], 0, .05)
    E["ultimo"] = t

    # a ventania de madrugada
    E["ventania"] = janela(t, T_VENTANIA, T_VENTANIA + 2.2, T_VENTANIA + 4.6, T_VENTANIA + 6.4) * 4.6
    apagar = suave((t - T_APAGAR) / 3.2)        # tela indo pro preto
    voltando = suave((t - T_REVIVE) / 9) * .62  # estrelas voltando devagar no fim

    fase = min(t, T_VENTANIA + 4) / DURACAO_DIA  # o céu congela na madrugada
    topo, meio, baixo = ceu_em(fase)
    escuro = (2, 3, 7)
    topo = mix(topo, escuro, apagar)
    meio = mix(meio, escuro, apagar)
    baixo = mix(baixo, escuro, apagar)
    noite = max(escuridao(fase), apagar)
    renascer = suave((t - T_REVIVE) / 4.5)
    luz = max((1 - .62 * noite) * (1 - apagar), renascer * .34)  # quanto o chão/plantas escurecem

    # ---- céu ----
    for item, y in faixas:
        pintar(item, hexc(cor_ceu(topo, meio, baixo, y)))

    # ---- sol / lua ----
    dia = clamp((fase - .02) / .04) * clamp((.70 - fase) / .05)
    if dia > .01:
        p = clamp((fase - .04) / .62)
        ax = -W / 2 + 120 + p * (W - 240)
        ay = CHAO_Y + 40 + math.sin(math.pi * p) * (H / 2 - 80)
        cor_sol = mix((255, 246, 208), (255, 158, 96), clamp((p - .55) / .45))
        for i, it in enumerate(astro_brilho):
            mostrar(it, True)
            circulo(it, ax, ay, 30 + i * 13)
            pintar(it, hexc(mix(cor_ceu(topo, meio, baixo, ay), cor_sol, (.22 - i * .042) * dia)))
        mostrar(astro, True)
        mostrar(astro_sombra, False)
        circulo(astro, ax, ay, 25)
        pintar(astro, hexc(mix(cor_ceu(topo, meio, baixo, ay), cor_sol, dia)))
    else:
        lua = clamp((fase - .70) / .06) * clamp((1.04 - fase) / .06) * (1 - apagar)
        mostrar(astro, lua > .01)
        mostrar(astro_sombra, lua > .01)
        p = clamp((fase - .70) / .32)
        ax = -W / 2 + 140 + p * (W - 280)
        ay = CHAO_Y + 90 + math.sin(math.pi * p) * (H / 2 - 130)
        for i, it in enumerate(astro_brilho):
            mostrar(it, lua > .01)
            if lua > .01:
                circulo(it, ax, ay, 28 + i * 14)
                pintar(it, hexc(mix(cor_ceu(topo, meio, baixo, ay), (200, 214, 255), (.13 - i * .022) * lua)))
        if lua > .01:
            circulo(astro, ax, ay, 26)
            pintar(astro, hexc(mix(cor_ceu(topo, meio, baixo, ay), (236, 240, 255), lua)))
            circulo(astro_sombra, ax + 11, ay + 7, 24)
            pintar(astro_sombra, hexc(cor_ceu(topo, meio, baixo, ay)))

    # ---- estrelas ----
    for i, s in enumerate(estrelas):
        if noite > .02 and (E["quadro"] + i) % 3:
            continue
        b = (noite * (1 - apagar) + voltando) * (.45 + .55 * math.sin(t * s["vel"] + s["fase"]))
        mostrar(s["item"], b > .04)
        if b > .04:
            circulo(s["item"], s["x"], s["y"], s["r"])
            pintar(s["item"], hexc(mix(cor_ceu(topo, meio, baixo, s["y"]), (255, 255, 240), b)))

    # ---- nuvens ----
    for n in nuvens:
        n["x"] += (n["vel"] + E["rajada"] * 20) * dt
        if n["x"] > W / 2 + 200:
            n["x"] = -W / 2 - 200
            n["y"] = random.uniform(90, H / 2 - 40)
        cor_nuvem = mix(cor_ceu(topo, meio, baixo, n["y"]), (255, 250, 245), (.55 - .35 * noite) * (1 - apagar))
        for it, (ox, oy, rr) in zip(n["itens"], n["forma"]):
            mostrar(it, apagar < .98)
            if apagar >= .98:
                continue
            circulo(it, n["x"] + ox * 60 * n["esc"], n["y"] + oy * 30 * n["esc"], rr * 34 * n["esc"])
            pintar(it, hexc(cor_nuvem))

    # ---- chão ----
    for item, y in chao_faixas:
        p = clamp((CHAO_Y + 24 - y) / (CHAO_Y + H / 2 + 24))
        cor = mix((92, 138, 78), (34, 58, 44), p)
        pintar(item, hexc(mix(cor_ceu(topo, meio, baixo, y), mix(cor, (30, 40, 60), .0), luz)))

    pts = [(-W, CHAO_Y - 200)]
    for i in range(41):
        x = -W / 2 - 40 + i * (W + 80) / 40
        pts.append((x, CHAO_Y + 14 * math.sin(x / 190) + 8 * math.sin(x / 70 + 1.2)))
    pts.append((W, CHAO_Y - 200))
    mover(morro, pts)
    pintar(morro, hexc(mix((104, 150, 84), (26, 44, 40), 1 - luz)))

    # ---- grama ----
    for ig, g in enumerate(grama):
        if (E["quadro"] + ig) % 2:
            continue
        v = vento_em(t + g["fase"], g["y"])
        topo_x = g["x"] + (g["curva"] + v * 1.5) * g["alt"] * .5
        meio_x = g["x"] + (g["curva"] + v) * g["alt"] * .18
        mover(g["item"], [(g["x"], g["y"]), (meio_x, g["y"] + g["alt"] * .55), (topo_x, g["y"] + g["alt"])])
        cor = mix((72, 122, 62), (146, 186, 88), g["tom"] * .6)
        pintar(g["item"], hexc(mix(cor_ceu(topo, meio, baixo, g["y"]), cor, luz * .96)))

    # ---- rajadas de vento ----
    if t > E["prox_rajada"]:
        E["prox_rajada"] = t + random.uniform(7, 15)
        E["rajada_ini"] = t
        E["rajada_forca"] = random.uniform(.5, 1.25)
    ini = E.get("rajada_ini", -99)
    k = (t - ini) / 2.6
    E["rajada"] = E.get("rajada_forca", 0) * math.sin(math.pi * clamp(k)) ** 1.4 if 0 <= k <= 1 else 0.0

    # ---- Árvore da Vida ----
    if t > T_ARVORE - .6:
        ta = t - T_ARVORE
        for g in galhos:
            k = clamp((ta - g["t0"]) / g["dur"])
            if k <= 0:
                continue
            if g.get("pronto"):
                continue
            mostrar(g["item"], True)
            mover(g["item"], [(g["x0"], g["y0"]),
                              (g["x0"] + (g["x1"] - g["x0"]) * k, g["y0"] + (g["y1"] - g["y0"]) * k)])
            pintar(g["item"], g["cor"])
            if k >= 1:
                g["pronto"] = True
        for i, f in enumerate(folhas_arv):
            if (E["quadro"] + i) % 3:
                continue
            k = clamp((ta - f["t0"]) / 1.6)
            mostrar(f["item"], k > .02)
            if k <= .02:
                continue
            b = k * (.5 + .5 * math.sin(t * 1.5 + f["fase"]))
            circulo(f["item"], f["x"] + math.sin(t * .6 + f["fase"]) * 1.6, f["y"], f["r"])
            pintar(f["item"], hexc(mix((4, 6, 12), mix((150, 200, 245), (236, 248, 255), f["k"]), b)))

    # ---- onda de luz que revive o jardim ----
    if T_REVIVE - .2 < t < T_REVIVE + 4:
        k = clamp((t - T_REVIVE) / 3.4)
        r = 40 + k * (W * .8)
        cv.itemconfigure(onda_luz, state="normal",
                         outline=hexc(mix((4, 6, 12), (190, 232, 255), (1 - k) ** 1.6)))
        cv.coords(onda_luz, ARV_X - r, -(ARV_Y + 120) - r * .55, ARV_X + r, -(ARV_Y + 120) + r * .55)
    elif t > T_REVIVE:
        cv.itemconfigure(onda_luz, state="hidden")

    # ---- tulipas ----
    if t > T_REVIVE and not E["reviveu"]:
        E["reviveu"] = True
        for tul in tulipas:
            tul["clara"], tul["escura"] = BRANCA
            tul["perdidas"] = set()
            tul["abre"] = None
            tul["arrancada"] = None
            tul["nasce"] = T_REVIVE + .2 + abs(tul["x"]) / W * 2.2 + random.uniform(0, .4)

    for tul in tulipas:
        # a ventania arranca a flor inteira
        if tul["arrancada"] is None and E["ventania"] > 2.2 and t < T_APAGAR and tul["abre"]:
            tul["arrancada"] = t
            for idx in [i for i in range(6) if i not in tul["perdidas"]]:
                soltar_petala(tul, idx, t)
        if tul["arrancada"] is not None:
            morto = clamp((t - tul["arrancada"]) / 2.4)
            if morto >= 1:
                mostrar(tul["caule"], False)
                for it in tul["folhas"] + tul["petalas_tras"] + tul["petalas_frente"]:
                    mostrar(it, False)
                mostrar(tul["miolo"], False)
                continue

        nasce = ease(clamp((t - tul["nasce"]) / 2.2))
        if nasce <= 0:
            mostrar(tul["caule"], False)
            for it in tul["folhas"] + tul["petalas_tras"] + tul["petalas_frente"]:
                mostrar(it, False)
            mostrar(tul["miolo"], False)
            continue
        mostrar(tul["caule"], True)

        quebrada = 0.0 if tul["arrancada"] is None else clamp((t - tul["arrancada"]) / 2.4)
        alt = tul["alt"] * nasce * (1 - .45 * quebrada)
        v = vento_em(t * tul["vel"] + tul["fase"], tul["y"])
        inclina = v * .5 + math.sin(t * 1.9 * tul["vel"] + tul["fase"]) * .045 + quebrada * 1.5
        base = (tul["x"], tul["y"])
        ponta = (tul["x"] + inclina * alt * .85, tul["y"] + alt)
        ctrl = (tul["x"] + inclina * alt * .28, tul["y"] + alt * .55)
        caule = [bezier(base, ctrl, ponta, i / 9) for i in range(10)]
        mover(tul["caule"], caule)
        pintar(tul["caule"], hexc(mix(cor_ceu(topo, meio, baixo, tul["y"]),
                                      mix((86, 142, 74), (92, 84, 60), quebrada), luz * (1 - quebrada))))

        # folhas
        for i, it in enumerate(tul["folhas"]):
            lado = 1 if i == 0 else -1
            ab = ease(clamp((t - tul["nasce"] - .5 - i * .25) / 1.5))
            mostrar(it, ab > .02)
            if ab > .02:
                comp = tul["alt"] * .55 * ab
                larg = 15 * tul["esc"] * ab
                forma = forma_folha(comp, larg, .55 + inclina * .8, lado)
                ang = inclina * .5 + lado * .12
                px, py = tul["x"], tul["y"] + 6
                mover(it, [(px + girar(a, b, ang)[0], py + girar(a, b, ang)[1]) for a, b in forma])
                pintar(it, hexc(mix(cor_ceu(topo, meio, baixo, py),
                                    mix((74, 132, 66), (120, 170, 86), .3 * (i + 1)),
                                    luz * (1 - quebrada))))

        # flor
        if tul["abre"] is None and nasce > .92:
            tul["abre"] = t + random.uniform(.1, .8)
        abertura = ease(clamp((t - tul["abre"]) / 2.1)) if tul["abre"] else 0.0
        fx, fy = ponta
        esc = tul["esc"]
        tamanho = (30 + 10 * abertura) * esc
        largura = (8.5 + 2.2 * abertura) * esc
        ang_caule = math.atan2(ponta[1] - ctrl[1], ponta[0] - ctrl[0]) - math.pi / 2
        respira = 1 + .02 * math.sin(t * 1.4 + tul["fase"])

        mostrar(tul["miolo"], abertura > .05)
        if abertura > .05:
            circulo(tul["miolo"], fx, fy + tamanho * .28, tamanho * .13)
            pintar(tul["miolo"], hexc(mix(cor_ceu(topo, meio, baixo, fy), (70, 52, 36), luz)))

        for grupo, itens in (("tras", tul["petalas_tras"]), ("frente", tul["petalas_frente"])):
            for i, it in enumerate(itens):
                idx = i if grupo == "tras" else i + 3
                if idx in tul["perdidas"]:
                    mostrar(it, False)
                    continue
                mostrar(it, True)
                base_ang = (-1, 0, 1)[i] * (.07 + .30 * abertura)
                if grupo == "tras":
                    base_ang *= 1.5
                ang = ang_caule + base_ang + math.sin(t * 1.1 + i + tul["fase"]) * .02
                forma = forma_petala(largura * respira * (1.1 if grupo == "tras" else 1),
                                     tamanho * respira * (1.06 if grupo == "tras" else 1),
                                     abertura * (1.35 if grupo == "tras" else 1))
                pts = []
                for a, b in forma:
                    gx, gy = girar(a, b, ang)
                    pts.append((fx + gx, fy + gy))
                mover(it, pts)
                cor = tul["escura"] if grupo == "tras" else mix(tul["clara"], tul["escura"], .12 * i)
                forca = luz if not E["reviveu"] else max(luz, .82)
                pintar(it, hexc(mix(cor_ceu(topo, meio, baixo, fy), cor, forca)))

        # solta pétala de vez em quando (mais fácil com vento forte)
        if abertura > .9 and t > E["prox_petala"]:
            E["prox_petala"] = t + random.uniform(1.6, 4.2) / (1 + E["rajada"] * 2.2)
            livres = [i for i in range(6) if i not in tul["perdidas"]]
            if len(livres) > 3 and random.random() < .5:
                soltar_petala(tul, random.choice(livres), t)
        if abertura > .5 and random.random() < .035:
            soltar_polen(fx + random.uniform(-20, 20), fy + random.uniform(-10, 20), t)

    # ---- pétalas caindo ----
    for p in petalas_caindo:
        if not p["vivo"]:
            continue
        idade = t - p["nasc"]
        p["vy"] += (-52 - p["vy"]) * .9 * dt
        p["vx"] += (vento_em(t + p["fase"], p["y"]) * 60 - p["vx"]) * 1.2 * dt
        p["vx"] += math.sin(idade * 3.1 + p["fase"]) * 26 * dt
        p["x"] += p["vx"] * dt
        p["y"] += p["vy"] * dt
        p["ang"] += p["giro"] * dt
        if p["y"] < CHAO_Y - 120 or abs(p["x"]) > W / 2 + 60:
            p["vivo"] = False
            mostrar(p["item"], False)
            continue
        mostrar(p["item"], True)
        virada = math.cos(idade * 2.4 + p["fase"])      # simula o rodopio
        forma = forma_petala(9 * p["esc"] * abs(virada) + 1.2, 26 * p["esc"], .5)
        pts = []
        for a, b in forma:
            gx, gy = girar(a, b - 12 * p["esc"], p["ang"])
            pts.append((p["x"] + gx, p["y"] + gy))
        mover(p["item"], pts)
        cor = mix(p["clara"], p["escura"], .5 - .5 * virada)
        pintar(p["item"], hexc(mix(cor_ceu(topo, meio, baixo, p["y"]), cor, luz * clamp(1.6 - idade / 9))))

    # ---- pólen / poeirinha de luz ----
    for ip, p in enumerate(polen):
        if not p["vivo"]:
            continue
        idade = t - p["nasc"]
        if (E["quadro"] + ip) % 2 and idade < p["vida"]:
            continue
        if idade > p["vida"]:
            p["vivo"] = False
            mostrar(p["item"], False)
            continue
        p["x"] += (p["vx"] + vento_em(t + p["fase"], p["y"]) * 34) * dt * 2
        p["y"] += p["vy"] * dt * 2
        a = math.sin(math.pi * idade / p["vida"]) * (.45 + .55 * math.sin(idade * 2.6 + p["fase"]))
        mostrar(p["item"], a > .12)
        if a <= .12:
            continue
        circulo(p["item"], p["x"] + math.sin(idade * 1.4 + p["fase"]) * 10, p["y"], p["r"])
        pintar(p["item"], hexc(mix(cor_ceu(topo, meio, baixo, p["y"]), (255, 248, 216), a * (.55 + .45 * noite))))

    # ---- vaga-lumes (só à noite) ----
    for iv, vl in enumerate(vagalumes):
        if (E["quadro"] + iv) % 2:
            continue
        b = noite * (.25 + .75 * max(0.0, math.sin(t * vl["vel"] * 2.4 + vl["fase"])) ** 3)
        mostrar(vl["item"], b > .12)
        mostrar(vl["brilho"], b > .12)
        if b <= .12:
            continue
        vl["x"] += (vl["dx"] + vento_em(t + vl["fase"], vl["y"]) * 20) * dt * 2
        vl["y"] += (vl["dy"] + math.sin(t * .9 + vl["fase"]) * 9) * dt * 2
        if vl["x"] > W / 2 + 20: vl["x"] = -W / 2 - 20
        if vl["x"] < -W / 2 - 20: vl["x"] = W / 2 + 20
        if vl["y"] > 160 or vl["y"] < CHAO_Y - 110:
            vl["dy"] *= -1
        fundo = cor_ceu(topo, meio, baixo, vl["y"])
        circulo(vl["brilho"], vl["x"], vl["y"], 6.5)
        pintar(vl["brilho"], hexc(mix(fundo, (200, 255, 150), b * .3)))
        circulo(vl["item"], vl["x"], vl["y"], 1.7)
        pintar(vl["item"], hexc(mix(fundo, (238, 255, 190), b)))

    # ---- borboletas (de dia) ----
    if t > E["prox_borboleta"] and noite < .25:
        E["prox_borboleta"] = t + random.uniform(11, 20)
        for b in borboletas:
            if not b["ativa"]:
                b.update(ativa=True, nasc=t, dur=random.uniform(9, 14),
                         y0=random.uniform(CHAO_Y + 40, 150), amp=random.uniform(30, 80),
                         lado=random.choice([-1, 1]), esc=random.uniform(.8, 1.3),
                         cor=random.choice([(255, 232, 150), (255, 190, 210), (200, 226, 255)]))
                break
    for b in borboletas:
        if not b["ativa"]:
            continue
        k = (t - b["nasc"]) / b["dur"]
        if k >= 1:
            b["ativa"] = False
            mostrar(b["asa1"], False); mostrar(b["asa2"], False); mostrar(b["corpo"], False)
            continue
        x = (-W / 2 - 60 + k * (W + 120)) * b["lado"] if b["lado"] > 0 else (W / 2 + 60 - k * (W + 120))
        y = b["y0"] + math.sin(k * 9) * b["amp"] * .35 + math.sin(k * 3.1) * b["amp"]
        bater = abs(math.sin(t * 11 + b["nasc"]))
        e = b["esc"]
        for it, lado in ((b["asa1"], 1), (b["asa2"], -1)):
            mostrar(it, True)
            asa = [(0, 0), (lado * 13 * e * (.25 + .75 * bater), 9 * e), (lado * 15 * e * (.25 + .75 * bater), -2 * e),
                   (lado * 7 * e * (.25 + .75 * bater), -10 * e)]
            mover(it, [(x + a, y + c) for a, c in asa])
            pintar(it, hexc(mix(cor_ceu(topo, meio, baixo, y), b["cor"], luz)))
        mostrar(b["corpo"], True)
        mover(b["corpo"], [(x, y - 7 * e), (x, y + 7 * e)])
        pintar(b["corpo"], hexc(mix(cor_ceu(topo, meio, baixo, y), (60, 48, 44), luz)))


# ================================================================
#  Loop com fps travado
# ================================================================
passo = 1.0 / FPS
proximo = time.perf_counter()
contagem, marca = 0, time.perf_counter()

try:
    while True:
        quadro(time.perf_counter() - inicio)
        screen.update()

        contagem += 1
        agora = time.perf_counter()
        if agora - marca >= .5:
            if MOSTRAR_FPS:
                cv.itemconfigure(txt_fps, text=f"{contagem / (agora - marca):.0f} fps")
            contagem, marca = 0, agora

        proximo += passo
        if proximo < time.perf_counter() - .1:
            proximo = time.perf_counter()
        while True:
            falta = proximo - time.perf_counter()
            if falta <= 0:
                break
            if falta > .002:
                time.sleep(falta - .0015)
except turtle.Terminator:
    pass
except tkinter.TclError as erro:
    if "application has been destroyed" not in str(erro) and "invalid command name" not in str(erro):
        raise