
import matplotlib.pyplot as plt
from model import run_simulation


def clean_timeseries(data, end_time):
    """Ayni timestamp icin yalnizca son durumu korur."""
    last_values = {}

    for time, value in data:
        last_values[time] = value

    points = sorted(last_values.items())

    if not points:
        return [0.0, end_time], [0, 0]

    if points[0][0] > 0:
        points.insert(0, (0.0, 0))

    if points[-1][0] < end_time:
        points.append((end_time, points[-1][1]))

    times = [point[0] for point in points]
    values = [point[1] for point in points]

    return times, values


def plot_queues(timeseries, end_time):
    queues = {
        "order": "Order Queue",
        "walkin_fulfill": "Walk-in Fulfillment Queue",
        "drive_fulfill": "Drive-through Fulfillment Queue"
    }

    fig, axes = plt.subplots(
        3, 1, figsize=(11, 9), sharex=True
    )

    for ax, (key, title) in zip(axes, queues.items()):
        queue_data = timeseries["Q"][key]

        times, values = clean_timeseries(
            queue_data, end_time
        )

        ax.step(times, values, where="post")
        ax.set_title(title)
        ax.set_ylabel("Queue Length")
        ax.set_xlim(0, end_time)
        ax.grid(True)

    axes[-1].set_xlabel("Time (minutes)")

    plt.tight_layout()
    plt.savefig(
        "queue_graphs.png",
        dpi=300,
        bbox_inches="tight"
    )
    plt.show()


def plot_busy_servers(timeseries, end_time):
    stations = {
        "order": "Order Takers",
        "walkin_fulfill": "Walk-in Fulfillment Workers",
        "drive_fulfill": "Drive-through Fulfillment Workers"
    }

    fig, axes = plt.subplots(
        3, 1, figsize=(11, 9), sharex=True
    )

    for ax, (key, title) in zip(axes, stations.items()):
        server_data = timeseries["B"][key]

        times, values = clean_timeseries(
            server_data, end_time
        )

        ax.step(times, values, where="post")
        ax.set_title(title)
        ax.set_ylabel("Busy Workers")
        ax.set_xlim(0, end_time)
        ax.grid(True)

    axes[-1].set_xlabel("Time (minutes)")

    plt.tight_layout()
    plt.savefig(
        "busy_servers_graphs.png",
        dpi=300,
        bbox_inches="tight"
    )
    plt.show()


if __name__ == "__main__":
    result = run_simulation(seed=42)

    real_timeseries = result["timeseries"]
    end_time = result["end_time"]

    plot_queues(real_timeseries, end_time)
    plot_busy_servers(real_timeseries, end_time)
