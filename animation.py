import pygame

from model import run_simulation, DEFAULT_PARAMS
from replay import state_at
from scene import WIDTH, HEIGHT, draw_scene


def main():
    # Gercek simulasyonu calistir
    result = run_simulation(seed=42)
    event_log = result["event_log"]
    end_time = result["end_time"]

    # Pygame baslat
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Fast-Food Restaurant Animation")
    clock = pygame.time.Clock()

    simulation_time = 0.0
    simulation_speed = 60.0
    running = True

    while running:
        dt = clock.tick(60) / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        # Simulasyon zamanini ilerlet
        simulation_time = min(
    simulation_time + dt * simulation_speed,
    end_time
)

        # Gercek olay kayitlarindan restoran durumunu al
        state = state_at(
            event_log,
            simulation_time,
            DEFAULT_PARAMS
        )

        # Restoran ekranini guncelle
        draw_scene(screen, state)
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()