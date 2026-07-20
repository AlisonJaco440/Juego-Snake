"""
JUEGO DE LA SERPIENTE (SNAKE)
=============================
Requisitos para ejecutarlo en Visual Studio Code:
    1. Tener Python instalado (3.8 o superior).
    2. Instalar la librería pygame. Abre una terminal en VS Code y escribe:
           pip install pygame
    3. Instalar numpy (normalmente ya viene instalado, pero por si acaso):
           pip install numpy
    4. Ejecutar este archivo con el botón "Run" de VS Code o con:
           python snake_game.py

Controles:
    Flechas del teclado -> mover la serpiente
    ENTER               -> seleccionar opción del menú
    ESC                 -> volver al menú / salir
"""

import pygame
import random
import sys
import numpy as np

# ----------------------------------------------------------------------
# CONFIGURACIÓN GENERAL
# ----------------------------------------------------------------------
pygame.init()
pygame.mixer.init(frequency=44100, size=-16, channels=1)

ANCHO, ALTO = 640, 480
TAM_CELDA = 20
FPS = 8  # Velocidad del juego (antes 12). Bajalo aun mas si quieres mas lento.

VENTANA = pygame.display.set_mode((ANCHO, ALTO))
pygame.display.set_caption("Snake - La Serpiente")
RELOJ = pygame.time.Clock()

FUENTE_GRANDE = pygame.font.SysFont("arial", 48, bold=True)
FUENTE_MEDIA = pygame.font.SysFont("arial", 28, bold=True)
FUENTE_CHICA = pygame.font.SysFont("arial", 20)

# Colores
NEGRO = (15, 15, 20)
BLANCO = (240, 240, 240)
GRIS = (100, 100, 100)
ROJO = (220, 60, 60)
AMARILLO = (240, 200, 40)
CELESTE = (60, 180, 220)

# Lista de colores por los que va cambiando la serpiente cada vez que come
COLORES_SERPIENTE = [
    (60, 200, 90),    # verde
    (60, 140, 220),   # azul
    (220, 60, 160),   # rosa
    (240, 200, 40),   # amarillo
    (220, 100, 40),   # naranja
    (160, 60, 220),   # morado
    (60, 220, 200),   # turquesa
]


# ----------------------------------------------------------------------
# SONIDOS GENERADOS POR CÓDIGO (no se necesitan archivos externos)
# ----------------------------------------------------------------------
def generar_sonido(frecuencia, duracion=0.12, volumen=0.4):
    """Genera un beep simple como objeto Sound de pygame."""
    muestras = int(44100 * duracion)
    t = np.linspace(0, duracion, muestras, False)
    onda = np.sin(frecuencia * t * 2 * np.pi)
    onda = (onda * volumen * 32767).astype(np.int16)
    # Se duplica a 2 columnas (estéreo) porque el mixer lo requiere así
    onda_estereo = np.column_stack((onda, onda))
    return pygame.sndarray.make_sound(onda_estereo)


SONIDO_COMER = generar_sonido(600, 0.10)
SONIDO_GAMEOVER = generar_sonido(150, 0.4)
SONIDO_SELECCION = generar_sonido(900, 0.06)


def generar_musica_fondo():
    """Genera una melodía corta que se repite en loop mientras se juega."""
    # Notas (frecuencias en Hz) de una melodía simple y relajante
    notas = [262, 294, 330, 294, 262, 220, 262, 330]
    duracion_nota = 0.30
    volumen = 0.12  # Volumen bajito para que no tape los efectos de sonido

    ondas = []
    for freq in notas:
        muestras = int(44100 * duracion_nota)
        t = np.linspace(0, duracion_nota, muestras, False)
        onda = np.sin(freq * t * 2 * np.pi)
        # Pequeño "fade out" en cada nota para que no truene al empalmar
        fade = np.linspace(1, 0, muestras)
        onda = onda * fade
        ondas.append(onda)

    melodia = np.concatenate(ondas)
    melodia = (melodia * volumen * 32767).astype(np.int16)
    melodia_estereo = np.column_stack((melodia, melodia))
    return pygame.sndarray.make_sound(melodia_estereo)


MUSICA_FONDO = generar_musica_fondo()


# ----------------------------------------------------------------------
# CLASE SERPIENTE
# ----------------------------------------------------------------------
class Serpiente:
    def __init__(self):
        self.cuerpo = [(ANCHO // 2, ALTO // 2)]
        self.direccion = (TAM_CELDA, 0)
        self.crecer = False
        self.color_index = 0

    def mover(self):
        cabeza_x, cabeza_y = self.cuerpo[0]
        dx, dy = self.direccion
        nueva_cabeza = (cabeza_x + dx, cabeza_y + dy)
        self.cuerpo.insert(0, nueva_cabeza)
        if not self.crecer:
            self.cuerpo.pop()
        else:
            self.crecer = False

    def cambiar_direccion(self, nueva_direccion):
        # Evita que la serpiente se devuelva sobre sí misma
        opuesta = (-self.direccion[0], -self.direccion[1])
        if nueva_direccion != opuesta:
            self.direccion = nueva_direccion

    def comer(self):
        self.crecer = True
        self.color_index = (self.color_index + 1) % len(COLORES_SERPIENTE)

    def choco_consigo_misma(self):
        return self.cuerpo[0] in self.cuerpo[1:]

    def choco_con_pared(self):
        x, y = self.cuerpo[0]
        return x < 0 or x >= ANCHO or y < 0 or y >= ALTO

    def color_actual(self):
        return COLORES_SERPIENTE[self.color_index]

    def dibujar(self, superficie):
        color = self.color_actual()
        for i, segmento in enumerate(self.cuerpo):
            rect = pygame.Rect(segmento[0], segmento[1], TAM_CELDA, TAM_CELDA)
            # La cabeza se dibuja un poco más clara para distinguirla
            if i == 0:
                c = tuple(min(255, c_val + 40) for c_val in color)
            else:
                c = color
            pygame.draw.rect(superficie, c, rect, border_radius=4)
            pygame.draw.rect(superficie, NEGRO, rect, width=1, border_radius=4)


# ----------------------------------------------------------------------
# FUNCIONES DE APOYO
# ----------------------------------------------------------------------
def generar_manzana(serpiente):
    while True:
        x = random.randrange(0, ANCHO, TAM_CELDA)
        y = random.randrange(0, ALTO, TAM_CELDA)
        if (x, y) not in serpiente.cuerpo:
            return (x, y)


def dibujar_manzana(superficie, pos):
    rect = pygame.Rect(pos[0], pos[1], TAM_CELDA, TAM_CELDA)
    pygame.draw.rect(superficie, ROJO, rect, border_radius=6)
    # tallito de la manzana
    pygame.draw.rect(superficie, (90, 60, 20),
                      (pos[0] + TAM_CELDA // 2 - 1, pos[1] - 4, 2, 5))


def dibujar_texto_centrado(superficie, texto, fuente, color, y):
    render = fuente.render(texto, True, color)
    rect = render.get_rect(center=(ANCHO // 2, y))
    superficie.blit(render, rect)


def dibujar_grilla(superficie):
    for x in range(0, ANCHO, TAM_CELDA):
        pygame.draw.line(superficie, (25, 25, 32), (x, 0), (x, ALTO))
    for y in range(0, ALTO, TAM_CELDA):
        pygame.draw.line(superficie, (25, 25, 32), (0, y), (ANCHO, y))


def dibujar_boton_volver(superficie, mouse_pos):
    """Dibuja una flechita en la esquina superior derecha para volver al menu.
    Devuelve el pygame.Rect del boton, para poder detectar el click."""
    ancho_boton, alto_boton = 40, 30
    rect_boton = pygame.Rect(ANCHO - ancho_boton - 10, 10, ancho_boton, alto_boton)

    esta_encima = rect_boton.collidepoint(mouse_pos)
    color_fondo = (70, 70, 80) if esta_encima else (45, 45, 55)

    pygame.draw.rect(superficie, color_fondo, rect_boton, border_radius=6)
    pygame.draw.rect(superficie, GRIS, rect_boton, width=1, border_radius=6)

    # Dibuja una flecha apuntando a la izquierda (<-) hecha con lineas
    cx = rect_boton.centerx
    cy = rect_boton.centery
    color_flecha = AMARILLO if esta_encima else BLANCO
    pygame.draw.line(superficie, color_flecha, (cx + 8, cy - 8), (cx - 6, cy), 3)
    pygame.draw.line(superficie, color_flecha, (cx + 8, cy + 8), (cx - 6, cy), 3)

    return rect_boton


# ----------------------------------------------------------------------
# PANTALLA: MENÚ PRINCIPAL
# ----------------------------------------------------------------------
def menu_principal():
    opciones = ["JUGAR", "INSTRUCCIONES", "SALIR"]
    seleccion = 0

    while True:
        VENTANA.fill(NEGRO)
        dibujar_texto_centrado(VENTANA, "SNAKE", FUENTE_GRANDE, (60, 220, 90), 110)
        dibujar_texto_centrado(VENTANA, "La serpiente que come manzanas",
                                FUENTE_CHICA, GRIS, 155)

        for i, opcion in enumerate(opciones):
            color = AMARILLO if i == seleccion else BLANCO
            prefijo = "> " if i == seleccion else "  "
            dibujar_texto_centrado(VENTANA, prefijo + opcion + " ", FUENTE_MEDIA,
                                    color, 250 + i * 50)

        dibujar_texto_centrado(VENTANA, "Usa las flechas arriba/abajo y ENTER para elegir",
                                FUENTE_CHICA, GRIS, 430)

        pygame.display.flip()

        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if evento.type == pygame.KEYDOWN:
                if evento.key == pygame.K_UP:
                    seleccion = (seleccion - 1) % len(opciones)
                    SONIDO_SELECCION.play()
                elif evento.key == pygame.K_DOWN:
                    seleccion = (seleccion + 1) % len(opciones)
                    SONIDO_SELECCION.play()
                elif evento.key == pygame.K_RETURN:
                    SONIDO_SELECCION.play()
                    if opciones[seleccion] == "JUGAR":
                        return "jugar"
                    elif opciones[seleccion] == "INSTRUCCIONES":
                        return "instrucciones"
                    elif opciones[seleccion] == "SALIR":
                        pygame.quit()
                        sys.exit()

        RELOJ.tick(FPS)


# ----------------------------------------------------------------------
# PANTALLA: INSTRUCCIONES
# ----------------------------------------------------------------------
def pantalla_instrucciones():
    fuente_texto = pygame.font.SysFont("arial", 18)
    lineas = [
        "COMO JUGAR:",
        "- Usa las flechas del teclado para mover la serpiente",
        "  (arriba, abajo, izquierda, derecha).",
        "- Come las manzanas rojas para crecer y sumar puntos.",
        "- Cada vez que comes una manzana, la serpiente",
        "  cambia de color y suena un efecto de sonido.",
        "- Si chocas contra el borde de la pantalla o contra",
        "  tu propio cuerpo, el juego termina.",
        "- Entre mas manzanas comas, mas larga se vuelve",
        "  la serpiente y mas dificil es esquivarte a ti mismo.",
        "- Puedes volver al menu presionando ESC o dandole",
        "  click a la flechita de la esquina superior derecha.",
        "",
        "Presiona ESC para volver al menu principal",
    ]

    while True:
        VENTANA.fill(NEGRO)
        dibujar_texto_centrado(VENTANA, "INSTRUCCIONES", FUENTE_MEDIA, CELESTE, 45)

        y = 90
        for linea in lineas:
            render = fuente_texto.render(linea, True, BLANCO)
            VENTANA.blit(render, (50, y))
            y += 24

        pygame.display.flip()

        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if evento.type == pygame.KEYDOWN and evento.key == pygame.K_ESCAPE:
                return

        RELOJ.tick(FPS)


# ----------------------------------------------------------------------
# PANTALLA: JUEGO
# ----------------------------------------------------------------------
def jugar():
    serpiente = Serpiente()
    manzana = generar_manzana(serpiente)
    puntos = 0

    # Se reproduce la música de fondo en loop infinito (loops=-1)
    MUSICA_FONDO.play(loops=-1)

    # Se inicializa con un rect vacío; se actualiza cada frame al dibujar el botón
    rect_boton_volver = pygame.Rect(0, 0, 0, 0)

    while True:
        # --- Eventos ---
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                MUSICA_FONDO.stop()
                pygame.quit()
                sys.exit()
            if evento.type == pygame.KEYDOWN:
                if evento.key == pygame.K_UP:
                    serpiente.cambiar_direccion((0, -TAM_CELDA))
                elif evento.key == pygame.K_DOWN:
                    serpiente.cambiar_direccion((0, TAM_CELDA))
                elif evento.key == pygame.K_LEFT:
                    serpiente.cambiar_direccion((-TAM_CELDA, 0))
                elif evento.key == pygame.K_RIGHT:
                    serpiente.cambiar_direccion((TAM_CELDA, 0))
                elif evento.key == pygame.K_ESCAPE:
                    MUSICA_FONDO.stop()
                    return puntos
            if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                if rect_boton_volver.collidepoint(evento.pos):
                    SONIDO_SELECCION.play()
                    MUSICA_FONDO.stop()
                    return puntos

        # --- Lógica ---
        serpiente.mover()

        if serpiente.cuerpo[0] == manzana:
            serpiente.comer()
            puntos += 1
            manzana = generar_manzana(serpiente)
            SONIDO_COMER.play()

        if serpiente.choco_con_pared() or serpiente.choco_consigo_misma():
            MUSICA_FONDO.stop()
            SONIDO_GAMEOVER.play()
            return puntos

        # --- Dibujo ---
        VENTANA.fill(NEGRO)
        dibujar_grilla(VENTANA)
        dibujar_manzana(VENTANA, manzana)
        serpiente.dibujar(VENTANA)

        texto_puntos = FUENTE_CHICA.render(f"Puntos: {puntos}", True, BLANCO)
        VENTANA.blit(texto_puntos, (10, 10))

        rect_boton_volver = dibujar_boton_volver(VENTANA, pygame.mouse.get_pos())

        pygame.display.flip()
        RELOJ.tick(FPS)


# ----------------------------------------------------------------------
# PANTALLA: GAME OVER
# ----------------------------------------------------------------------
def pantalla_game_over(puntos):
    opciones = ["JUGAR DE NUEVO", "MENU PRINCIPAL", "SALIR"]
    seleccion = 0

    while True:
        VENTANA.fill(NEGRO)
        dibujar_texto_centrado(VENTANA, "GAME OVER", FUENTE_GRANDE, ROJO, 100)
        dibujar_texto_centrado(VENTANA, f"Puntuacion final: {puntos}",
                                FUENTE_MEDIA, BLANCO, 160)

        for i, opcion in enumerate(opciones):
            color = AMARILLO if i == seleccion else BLANCO
            prefijo = "> " if i == seleccion else "  "
            dibujar_texto_centrado(VENTANA, prefijo + opcion + " ", FUENTE_MEDIA,
                                    color, 250 + i * 50)

        pygame.display.flip()

        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if evento.type == pygame.KEYDOWN:
                if evento.key == pygame.K_UP:
                    seleccion = (seleccion - 1) % len(opciones)
                    SONIDO_SELECCION.play()
                elif evento.key == pygame.K_DOWN:
                    seleccion = (seleccion + 1) % len(opciones)
                    SONIDO_SELECCION.play()
                elif evento.key == pygame.K_RETURN:
                    SONIDO_SELECCION.play()
                    if opciones[seleccion] == "JUGAR DE NUEVO":
                        return "jugar"
                    elif opciones[seleccion] == "MENU PRINCIPAL":
                        return "menu"
                    elif opciones[seleccion] == "SALIR":
                        pygame.quit()
                        sys.exit()

        RELOJ.tick(FPS)


# ----------------------------------------------------------------------
# BUCLE PRINCIPAL DEL PROGRAMA
# ----------------------------------------------------------------------
def main():
    estado = "menu"

    while True:
        if estado == "menu":
            eleccion = menu_principal()
            if eleccion == "jugar":
                estado = "jugar"
            elif eleccion == "instrucciones":
                pantalla_instrucciones()
                estado = "menu"

        elif estado == "jugar":
            puntos = jugar()
            estado = "gameover"
            puntos_finales = puntos

        elif estado == "gameover":
            eleccion = pantalla_game_over(puntos_finales)
            estado = eleccion  # "jugar" o "menu"


if __name__ == "__main__":
    main()