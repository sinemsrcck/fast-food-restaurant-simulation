
import pygame

from model import run_simulation, DEFAULT_PARAMS
from replay import state_at
from scene import WIDTH, HEIGHT, draw_scene


def main():
    # Tum fonksiyonlar icin ortak parametreler
    params = DEFAULT_PARAMS.copy()

    # Gercek simulasyonu calistir
    result = run_simulation(seed=42, params=params)
    event_log = result["event_log"]
    end_time = result["end_time"]

    # Pygame baslat
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Fast-Food Restaurant Animation")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("Arial", 24, bold=True)

    # Simulasyon ayarlari
    simulation_time = 0.0
    simulation_speed = 20.0
    paused = False
    running = True

    while running:
        dt = clock.tick(60) / 1000.0

        # Klavye ve pencere olaylarini kontrol et
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN:
                # Space: Duraklat / Devam ettir
                if event.key == pygame.K_SPACE:
                    paused = not paused

                # Sol ok: Hizi azalt
                elif event.key == pygame.K_LEFT:
                    simulation_speed = max(
                        5.0, simulation_speed - 5.0
                    )

                # Sag ok: Hizi artir
                elif event.key == pygame.K_RIGHT:
                    simulation_speed = min(
                        100.0, simulation_speed + 5.0
                    )

        if not running:
            break

        # Simulasyon duraklatilmamissa zamani ilerlet
        if not paused:
            simulation_time = min(
                simulation_time + dt * simulation_speed,
                end_time
            )

        # Gercek olay kayitlarindan restoran durumunu al
        state = state_at(
            event_log,
            simulation_time,
            params
        )

        # Restoran ekranini guncelle
        draw_scene(screen, state, params)

        # Mevcut simulasyon hizini goster
        speed_text = font.render(
            f"Speed: {simulation_speed:.0f}x",
            True,
            (255, 255, 255)
        )

        # Hiz gostergesi icin koyu arka plan
        pygame.draw.rect(
           screen,
          (35, 45, 65),
          (WIDTH - 190, 10, 180, 40)
            )
        screen.blit(speed_text, (WIDTH - 180, 15))

        # Simulasyon duraklatildiysa PAUSED yazisini goster
        if paused:
            pause_text = font.render(
                "PAUSED",
                True,
                (255, 80, 80)
            )

            pygame.draw.rect(
            screen,
            (35, 45, 65),
            (WIDTH - 190, 48, 180, 40)
    )
            screen.blit(pause_text, (WIDTH - 180, 60))

        # Ekrani her dongude yenile
        pygame.display.flip()

    # Pygame'i kapat
    pygame.quit()


if __name__ == "__main__":
    main()
