import pygame
from model import DEFAULT_PARAMS

# Pencere boyutları
WIDTH = 1100
HEIGHT = 700

# Renkler
BACKGROUND = (238, 242, 247)
DARK = (35, 45, 65)
WHITE = (255, 255, 255)
GREEN = (75, 170, 115)
BLUE = (65, 140, 220)
ORANGE = (245, 170, 65)
GRAY = (200, 210, 220)


def draw_text(screen, text, x, y, size=24, color=DARK):
    font = pygame.font.SysFont("arial", size)
    image = font.render(text, True, color)
    screen.blit(image, (x, y))


def draw_scene(screen, state=None, params=None):
    if params is None:
        params = DEFAULT_PARAMS

    # Arka plan
    screen.fill(BACKGROUND)

    # Restoran başlığı
    pygame.draw.rect(screen, DARK, (0, 0, WIDTH, 90))
    draw_text(
        screen,
        "FAST-FOOD RESTAURANT SIMULATION",
        260, 28, 32, WHITE
    )

    # Ortak sipariş alanı
    pygame.draw.rect(
        screen, ORANGE, (300, 130, 500, 130),
        border_radius=15
    )
    draw_text(screen, "SHARED ORDER STATION", 395, 155, 26)
    order_count = params["n_order_takers"]

    draw_text(
        screen,
        f"Order Takers: {order_count} Workers",
        420, 205, 21
    )
        # Siparis gorevlilerinin doluluk durumunu goster
    if state is not None:
        order_servers = state["servers"]["order"]

        for i, customer_id in enumerate(order_servers):
            x = 550 + (i - (len(order_servers) - 1) / 2) * 85
            y = 245

            # Yesil: mesgul, gri: bos
            color = GREEN if customer_id is not None else GRAY

            pygame.draw.circle(
                screen,
                color,
                (int(x), y),
                12
            )
                        # Siparis alan calisanin musteri numarasi
            if customer_id is not None:
                draw_text(
                    screen,
                    str(customer_id),
                    int(x) - 8,
                    y + 15,
                    16,
                    DARK
                )
                    # Ortak siparis kuyrugunu goster
    if state is not None:
        order_queue = state["queues"]["order"]

        # Kuyruk basligi solda
        draw_text(
            screen,
            f"Order Queue: {len(order_queue)}",
            310, 290, 18, DARK
        )

        # Musteriler basligin saginda
        for i, customer_id in enumerate(order_queue[:10]):
            x = 510 + (i % 10) * 26
            y = 305

            customer_type = state["types"][customer_id]
            color = GREEN if customer_type == "walkin" else BLUE

            pygame.draw.circle(
                screen,
                color,
                (x, y),
                9
            )

    # Walk-in bölümü
    pygame.draw.rect(
        screen, GREEN, (70, 320, 450, 280),
        border_radius=15
    )
    draw_text(screen, "WALK-IN AREA", 190, 345, 28, WHITE)
    walkin_count = params["n_walkin_workers"] 

    draw_text(
        screen,
        f"Fulfillment Workers: {walkin_count}",
        155, 395, 22, WHITE
    )
        # Walk-in calisanlarinin doluluk durumu
    if state is not None:
        walkin_servers = state["servers"]["walkin_fulfill"]

        for i, customer_id in enumerate(walkin_servers):
            x = 250 + i * 85
            y = 435

            # Mesgul: turuncu, bos: gri
            color = ORANGE if customer_id is not None else GRAY

            pygame.draw.circle(
                screen,
                color,
                (x, y),
                13
            )

            # Hizmet verilen musterinin numarasi
            if customer_id is not None:
                draw_text(
                    screen,
                    str(customer_id),
                    x - 8,
                    y + 18,
                    16,
                    WHITE
                )

    draw_text(screen, "Customer Queue", 205, 490, 22, WHITE)
        # Walk-in kuyrugundaki musterileri goster
    if state is not None:
        walkin_queue = state["queues"]["walkin_fulfill"]

        for i, customer_id in enumerate(walkin_queue[:8]):
            x = 120 + (i % 4) * 95
            y = 535 + (i // 4) * 45

            pygame.draw.circle(screen, WHITE, (x, y), 15)

            draw_text(
                screen,
                str(customer_id),
                x - 10,
                y - 10,
                16,
                DARK
            )
            # Ekrana sigmayan musterilerin sayisini goster
        remaining_walkin = len(walkin_queue) - 8

        if remaining_walkin > 0:
            draw_text(
                screen,
                f"+{remaining_walkin} more",
                365, 490, 18, WHITE
            )
    # Drive-through bölümü
    pygame.draw.rect(
        screen, BLUE, (580, 320, 450, 280),
        border_radius=15
    )
    draw_text(screen, "DRIVE-THROUGH AREA", 675, 345, 28, WHITE)
    drive_count = params["n_drive_workers"] 

    draw_text(
        screen,
        f"Fulfillment Workers: {drive_count}",
        665, 390, 22, WHITE
    )     # Drive-through calisanlarinin doluluk durumu
    if state is not None:
        drive_servers = state["servers"]["drive_fulfill"]

        for i, customer_id in enumerate(drive_servers):
            x = 760 + i * 85
            y = 450

            # Mesgul: turuncu, bos: gri
            color = ORANGE if customer_id is not None else GRAY

            pygame.draw.circle(
                screen,
                color,
                (x, y),
                13
            )
                        # Siparis verilen musteri numarasi
            if customer_id is not None:
                draw_text(
                    screen,
                    str(customer_id),
                    int(x) - 8,
                    y + 17,
                    16,
                    WHITE
                )
    draw_text(screen, "Vehicle Queue", 745, 495, 22, WHITE)
        # Drive-through kuyrugundaki araclari goster
    if state is not None:
        drive_queue = state["queues"]["drive_fulfill"]

        for i, customer_id in enumerate(drive_queue[:8]):
            row = i // 4
            col = i % 4

            x = 635 + col * 95
            y = 525 + row * 38

            # Arac govdesi
            pygame.draw.rect(
                screen,
                WHITE,
                (x, y, 65, 30),
                border_radius=7
            )

            # Arac cami
            pygame.draw.rect(
                screen,
                DARK,
                (x + 12, y + 5, 20, 10),
                border_radius=3
            )
                        # Aracin tekerlekleri
            pygame.draw.circle(
                screen,
                DARK,
                (x + 15, y + 30),
                7
            )

            pygame.draw.circle(
                screen,
                DARK,
                (x + 50, y + 30),
                7
            )

            # Musteri numarasi
            draw_text(
                screen,
                str(customer_id),
                x + 36,
                y + 7,
                15,
                DARK
            )
        # Ekrana sigmayan araclarin sayisini goster
        remaining_drive = len(drive_queue) - 8

        if remaining_drive > 0:
            draw_text(
                screen,
                f"+{remaining_drive} more",
                895, 495, 18, WHITE
            )
    # Alt bilgi
    draw_text(
        screen,
        "Discrete Event Simulation - SimPy + Pygame",
        320, 650, 22
    )
        # Canli simulasyon istatistikleri
    if state is not None:
        minute = state["t"]
        served = state["stats"]["served"]
        in_system = state["stats"]["in_system"]

        draw_text(
            screen,
            f"Time: {minute:.1f} min",
            80, 615, 20
        )

        draw_text(
            screen,
            f"Served: {served}",
            420, 615, 20
        )

        draw_text(
            screen,
            f"In System: {in_system}",
            750, 615, 20
        )


def main():
    pygame.init()

    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Fast-Food Restaurant Simulation")

    clock = pygame.time.Clock()
    running = True

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        draw_scene(screen)
        pygame.display.flip()
        clock.tick(60)

    pygame.quit()


if __name__ == "__main__":
    main()
