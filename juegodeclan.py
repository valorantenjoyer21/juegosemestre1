import pygame
import sys
import os
from enum import Enum
from typing import List, Optional

pygame.init()

SCREEN_WIDTH = 1000
SCREEN_HEIGHT = 700
FPS = 60

COLOR_BG = (20, 20, 20)
COLOR_TEXT = (240, 240, 240)
COLOR_PRIMARY = (0, 230, 180)
COLOR_ACCENT = (255, 100, 100)
COLOR_WARNING = (255, 190, 50)
COLOR_MUTED = (140, 130, 160)

class GameState(Enum):
    MENU = 1
    PLAYING = 2
    GAME_OVER = 3
    WIN = 4

class Player:
    def __init__(self):
        self.health = 100
        self.sanity = 100
        self.inventory: List[str] = []
        self.current_room = 0

    def modify_health(self, amount: int):
        self.health = max(0, min(100, self.health + amount))

    def modify_sanity(self, amount: int):
        self.sanity = max(0, min(100, self.sanity + amount))

    def add_item(self, item: str):
        if item not in self.inventory:
            self.inventory.append(item)

    def has_item(self, item: str) -> bool:
        return item in self.inventory

    def is_alive(self) -> bool:
        return self.health > 0 and self.sanity > 0

class Decision:
    def __init__(
        self,
        text: str,
        consequence: str,
        next_room: Optional[int],
        health_change: int = 0,
        sanity_change: int = 0,
        item_reward: Optional[str] = None,
        item_requirement: Optional[str] = None,
        is_winning: bool = False
    ):
        self.text = text
        self.consequence = consequence
        self.next_room = next_room
        self.health_change = health_change
        self.sanity_change = sanity_change
        self.item_reward = item_reward
        self.item_requirement = item_requirement
        self.is_winning = is_winning

class Room:
    def __init__(self, room_id: int, name: str, description: str, decisions: List[Decision]):
        self.room_id = room_id
        self.name = name
        self.description = description
        self.decisions = decisions

    def get_available_decisions(self, player: Player) -> List[Decision]:
        available = []
        for d in self.decisions:
            if d.item_requirement is None or player.has_item(d.item_requirement):
                available.append(d)
        return available

class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Entre la Vida y el Error")
        self.clock = pygame.time.Clock()
        self.running = True
        
        self.font = pygame.font.SysFont("Arial", 20)

        self.player = Player()
        self.rooms = self._create_rooms()
        self.state = GameState.MENU
        
        self.selected_decision = 0
        self.last_consequence = ""

    def _create_rooms(self) -> List[Room]:
        rooms = []

        rooms.append(Room(
            0,
            "1. Sótano de Contención (El Despertar)",
            "Despiertas desorientado sobre una silla volcada en el sótano del complejo.\n"
            "La alarma de emergencia parpadea en rojo y el aire huele a óxido.\n"
            "La única salida es una pesada trampilla metálica cerrada en el techo.",
            [
                Decision("Buscar en el panel de herramientas roto", "Encuentras una Linterna de mano.", 1, sanity_change=-5, item_reward="linterna"),
                Decision("Intentar abrir la trampilla de hierro a golpes", "La escotilla está oxidada. Solo logras lastimarte los puños.", 1, health_change=-15)
            ]
        ))

        rooms.append(Room(
            1,
            "2. Pasillo de Tuberías (Bloqueo Térmico)",
            "Subes al pasillo técnico superior, pero una tubería rota expulsa\n"
            "vapor sobrecalentado a gran presión. El calor es asfixiante y no ves nada.",
            [
                Decision("Usar la Linterna para inspeccionar la densa niebla", "Cierras la válvula y encuentras una Llave de Tuercas.", 2, item_requirement="linterna", item_reward="llave_de_tuercas", sanity_change=5),
                Decision("Cruzar el pasillo corriendo a ciegas entre el vapor", "Sufres graves quemaduras térmicas y pánico en la nube ardiente.", 2, health_change=-20, sanity_change=-10)
            ]
        ))

        rooms.append(Room(
            2,
            "3. Cabina de Control Central",
            "Llegas a la sala de mandos. Todas las pantallas parpadean sin señal.\n"
            "El disyuntor principal que alimenta el ascensor del sector está apagado.",
            [
                Decision("Usar la Llave para reparar los fusibles del panel", "La red eléctrica vuelve a zumbar.", 3, item_requirement="llave_de_tuercas", item_reward="energia_restaurada", sanity_change=10),
                Decision("Empalmar los cables de alta tensión con tus manos", "¡Sufres una violenta descarga! Pero restableces la energía.", 3, health_change=-30, item_reward="energia_restaurada"),
                Decision("Ignorar el panel eléctrico y avanzar a oscuras", "La tenebrosa penumbra desgasta tu mente en el camino.", 3, sanity_change=-15)
            ]
        ))

        rooms.append(Room(
            3,
            "4. Comedor de Personal Devastado",
            "Un área común destruida a toda prisa durante la evacuación.\n"
            "El olor a comida descompuesta es penetrante y hay un casillero cerrado.",
            [
                Decision("Forzar la cerradura del casillero metálico", "Consigues abrirlo y tomas una Tarjeta de Acceso militar.", 4, item_reward="tarjeta_acceso", sanity_change=-5),
                Decision("Consumir una ración de emergencia enlatada", "Recuperas fuerzas físicas, pero sospechas que está contaminada.", 4, health_change=25, sanity_change=-15),
                Decision("Ignorar los suministros y avanzar rápido", "Caminas directo hacia la zona de laboratorios.", 4)
            ]
        ))

        rooms.append(Room(
            4,
            "5. Laboratorio de Biología (Zona Cero)",
            "El núcleo del desastre. Hay viales rotos y fluidos químicos brillando.\n"
            "Una compuerta acorazada antipánico bloquea la única salida al ascensor.",
            [
                Decision("Deslizar la Tarjeta de Acceso en el lector magnético", "La compuerta blindada se eleva con un pitido verde.", 5, item_requirement="tarjeta_acceso", sanity_change=10),
                Decision("Intentar forzar o hackear manualmente los cables", "Fallas el puente y el sistema de cuarentena rocía gas tóxico.", 4, health_change=-20, sanity_change=-10)
            ]
        ))

        rooms.append(Room(
            5,
            "6. Plataforma del Ascensor de Carga",
            "Llegas ante el enorme montacargas que asciende directamente a la azotea.\n"
            "Si no reactivaste la energía de la central, el ascensor no responderá.",
            [
                Decision("Llamar al ascensor eléctrico desde el panel táctil", "La cabina responde y te eleva con seguridad al exterior.", 6, item_requirement="energia_restaurada", sanity_change=15),
                Decision("Escalar a pulso por los cables y vigas a oscuras", "Te resbalas en la grasienta oscuridad y caes varios metros.", 6, health_change=-35, sanity_change=-20)
            ]
        ))

        rooms.append(Room(
            6,
            "7. Azotea y Helipuerto (La Salvación)",
            "El aire fresco de la noche te golpea de lleno. Frente a ti,\n"
            "un helicóptero de rescate gira sus hélices esperando tu abordaje.\n"
            "¡Has sobrevivido a la instalación y logrado tu libertad con éxito!",
            []
        ))

        return rooms

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
                
            elif event.type == pygame.KEYDOWN:
                if self.state == GameState.MENU:
                    if event.key == pygame.K_SPACE:
                        self.state = GameState.PLAYING
                        self.player = Player()
                        self.last_consequence = ""
                        self.selected_decision = 0
                        
                elif self.state == GameState.PLAYING:
                    current_room = self.rooms[self.player.current_room]
                    available = current_room.get_available_decisions(self.player)
                    
                    if len(available) > 0:
                        if event.key == pygame.K_UP:
                            self.selected_decision = (self.selected_decision - 1) % len(available)
                        elif event.key == pygame.K_DOWN:
                            self.selected_decision = (self.selected_decision + 1) % len(available)
                        elif event.key == pygame.K_RETURN:
                            self.make_decision(available[self.selected_decision])
                    else:
                        if event.key == pygame.K_RETURN:
                            self.state = GameState.WIN
                        
                elif self.state in (GameState.GAME_OVER, GameState.WIN):
                    if event.key == pygame.K_r:
                        self.state = GameState.MENU

    def make_decision(self, decision: Decision):
        self.player.modify_health(decision.health_change)
        self.player.modify_sanity(decision.sanity_change)
        self.last_consequence = decision.consequence

        if decision.item_reward:
            self.player.add_item(decision.item_reward)

        if decision.is_winning:
            self.state = GameState.WIN
        elif not self.player.is_alive():
            self.state = GameState.GAME_OVER
        elif decision.next_room is not None:
            self.player.current_room = decision.next_room
            self.selected_decision = 0

    def update(self):
        pass

    def draw(self):
        self.screen.fill(COLOR_BG)
        
        if self.state == GameState.MENU:
            self.draw_menu()
        elif self.state == GameState.PLAYING:
            self.draw_room()
        elif self.state == GameState.GAME_OVER:
            self.draw_game_over()
        elif self.state == GameState.WIN:
            self.draw_win()
            
        pygame.display.flip()

    def draw_menu(self):
        title = self.font.render("ENTRE LA VIDA Y EL ERROR", True, COLOR_PRIMARY)
        self.screen.blit(title, (50, 100))
        
        subtitle = self.font.render("Aventura de Supervivencia y Elección", True, COLOR_MUTED)
        self.screen.blit(subtitle, (50, 140))
        
        desc_lines = [
            "• Explora las salas para encontrar objetos útiles.",
            "• Algunas opciones te costarán Salud o Cordura.",
            "• Restablecer la energía eléctrica te facilitará la huida.",
        ]
        y = 200
        for line in desc_lines:
            text = self.font.render(line, True, COLOR_TEXT)
            self.screen.blit(text, (50, y))
            y += 35

        start_txt = self.font.render("Presiona ESPACIO para comenzar", True, COLOR_ACCENT)
        self.screen.blit(start_txt, (50, 350))

        cover_rect = pygame.Rect(550, 100, 400, 480)
        pygame.draw.rect(self.screen, COLOR_MUTED, cover_rect, 2)

        image_loaded = False
        full_path = os.path.join(os.path.dirname(__file__), "portada.png")
        if os.path.exists(full_path):
            try:
                img = pygame.image.load(full_path).convert_alpha()
                img_scaled = pygame.transform.smoothscale(img, (396, 476))
                self.screen.blit(img_scaled, (552, 102))
                image_loaded = True
            except Exception as e:
                print(f"Error al cargar portada.png: {e}")

        if not image_loaded:
            ph_title = self.font.render("Portada del Juego", True, COLOR_MUTED)
            ph_title_rect = ph_title.get_rect(center=(750, 320))
            self.screen.blit(ph_title, ph_title_rect)

            ph_file = self.font.render("[portada.png]", True, COLOR_PRIMARY)
            ph_file_rect = ph_file.get_rect(center=(750, 350))
            self.screen.blit(ph_file, ph_file_rect)

    def draw_room(self):
        current_room = self.rooms[self.player.current_room]
        y = 50
        
        name_surface = self.font.render(current_room.name, True, COLOR_PRIMARY)
        self.screen.blit(name_surface, (50, y))
        y += 50
        
        if self.last_consequence:
            cons_surface = self.font.render(f"Resultado: {self.last_consequence}", True, COLOR_WARNING)
            self.screen.blit(cons_surface, (50, y))
            y += 45
            
        for line in current_room.description.split('\n'):
            desc_surface = self.font.render(line, True, COLOR_TEXT)
            self.screen.blit(desc_surface, (50, y))
            y += 25
        y += 35
        
        available_decisions = current_room.get_available_decisions(self.player)
        if len(available_decisions) > 0:
            for i, decision in enumerate(available_decisions):
                prefix = "> " if i == self.selected_decision else "  "
                color = COLOR_PRIMARY if i == self.selected_decision else COLOR_TEXT
                dec_surface = self.font.render(f"{prefix}{decision.text}", True, color)
                self.screen.blit(dec_surface, (50, y))
                y += 35
            y += 20
            ctrl_surface = self.font.render("FLECHAS (↑/↓) para elegir, ENTER para confirmar", True, COLOR_MUTED)
            self.screen.blit(ctrl_surface, (50, y))
        else:
            win_surface = self.font.render("¡Escape Completado con Éxito!", True, COLOR_PRIMARY)
            self.screen.blit(win_surface, (50, y))
            y += 35
            ctrl_surface = self.font.render("Presiona ENTER para finalizar la aventura", True, COLOR_ACCENT)
            self.screen.blit(ctrl_surface, (50, y))
        
        y_stats = 540
        stats_str = f"SALUD: {self.player.health}%  |  CORDURA: {self.player.sanity}%"
        stats_surface = self.font.render(stats_str, True, COLOR_ACCENT)
        self.screen.blit(stats_surface, (50, y_stats))
        
        translated_items = []
        for item in self.player.inventory:
            if item == "linterna":
                translated_items.append("Linterna Vieja 🔦")
            elif item == "llave_de_tuercas":
                translated_items.append("Llave de Tuercas 🔧")
            elif item == "energia_restaurada":
                translated_items.append("Energía Reactivada ⚡")
            elif item == "tarjeta_acceso":
                translated_items.append("Tarjeta de Acceso 💳")
            else:
                translated_items.append(item.replace("_", " ").title())
                
        inv_str = "INVENTARIO: " + (", ".join(translated_items) if translated_items else "Vacío")
        inv_surface = self.font.render(inv_str, True, COLOR_TEXT)
        self.screen.blit(inv_surface, (50, y_stats + 30))

    def draw_game_over(self):
        title = self.font.render("GAME OVER", True, COLOR_ACCENT)
        self.screen.blit(title, (200, 200))
        desc = self.font.render("Tus barras de estado llegaron a cero.", True, COLOR_TEXT)
        self.screen.blit(desc, (200, 250))
        restart = self.font.render("Presiona R para volver al Menú Principal", True, COLOR_PRIMARY)
        self.screen.blit(restart, (200, 300))

    def draw_win(self):
        title = self.font.render("¡¡¡SOBREVIVISTE!!!", True, COLOR_PRIMARY)
        self.screen.blit(title, (200, 200))
        desc = self.font.render("Has logrado escapar del complejo con éxito.", True, COLOR_TEXT)
        self.screen.blit(desc, (200, 250))
        stats = self.font.render(f"Salud final: {self.player.health}%  |  Cordura final: {self.player.sanity}%", True, COLOR_WARNING)
        self.screen.blit(stats, (200, 290))
        restart = self.font.render("Presiona R para volver al Menú Principal", True, COLOR_ACCENT)
        self.screen.blit(restart, (200, 340))

    def run(self):
        while self.running:
            self.handle_events()
            self.update()
            self.draw()
            self.clock.tick(FPS)
            
        pygame.quit()
        sys.exit()

if __name__ == "__main__":
    game = Game()
    game.run()
