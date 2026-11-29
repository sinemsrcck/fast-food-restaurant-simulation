
import matplotlib.pyplot as plt
from model import run_simulation


def plot_queues(timeseries):
    # Üç kuyruğun isimleri
    queues = {
        "order": "Order Queue",
        "walkin_fulfill": "Walk-in Fulfillment Queue",
        "drive_fulfill": "Drive-through Fulfillment Queue"
    }

    # Üç grafik için alan oluştur
    fig, axes = plt.subplots(3, 1, figsize=(11, 9))

    for ax, (key, title) in zip(axes, queues.items()):

        # İlgili kuyruğun verilerini al
        queue_data = timeseries["Q"][key]

        # Zaman ve kuyruk uzunluklarını ayır
        times = [point[0] for point in queue_data]
        values = [point[1] for point in queue_data]

        # Basamak grafiğini çiz
        ax.step(times, values, where="post")

        ax.set_title(title)
        ax.set_xlabel("Time (minutes)")
        ax.set_ylabel("Queue Length")
        ax.grid(True)

    plt.tight_layout()
    plt.savefig("queue_graphs.png", dpi=300, bbox_inches="tight")
    plt.show()


# Geçici test verileri

fake_timeseries = {
    "Q": {
        "order": [
            (0, 0), (2, 1), (5, 3),
            (8, 2), (12, 0)
        ],
        "walkin_fulfill": [
            (0, 0), (3, 1), (6, 2),
            (9, 3), (12, 1), (15, 0)
        ],
        "drive_fulfill": [
            (0, 0), (4, 1), (7, 2),
            (10, 1), (14, 0)
        ]
    },

    "B": {
        "order": [
            (0, 0), (1, 1), (3, 2),
            (6, 3), (9, 1), (12, 0)
        ],
        "walkin_fulfill": [
            (0, 0), (3, 1), (5, 2),
            (10, 1), (15, 0)
        ],
        "drive_fulfill": [
            (0, 0), (4, 1), (7, 2),
            (11, 1), (14, 0)
        ]
    }
}




def plot_busy_servers(timeseries):
    stations = {
        "order": "Order Takers",
        "walkin_fulfill": "Walk-in Fulfillment Workers",
        "drive_fulfill": "Drive-through Fulfillment Workers"
    }

    fig, axes = plt.subplots(3, 1, figsize=(11, 9))

    for ax, (key, title) in zip(axes, stations.items()):
        server_data = timeseries["B"][key]

        times = [point[0] for point in server_data]
        values = [point[1] for point in server_data]

        ax.step(times, values, where="post")

        ax.set_title(title)
        ax.set_xlabel("Time (minutes)")
        ax.set_ylabel("Busy Workers")
        ax.grid(True)

    plt.tight_layout()
    plt.savefig("busy_servers_graphs.png", dpi=300, bbox_inches="tight")
    plt.show()



if __name__ == "__main__":
    # Simülasyonu çalıştır
    result = run_simulation(seed=42)

    # Gerçek zaman serilerini al
    real_timeseries = result["timeseries"]

    # Grafikleri oluştur
    plot_queues(real_timeseries)
    plot_busy_servers(real_timeseries)


