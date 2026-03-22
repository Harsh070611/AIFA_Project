"""
2D Grid visualization and animation for microfluidic droplet routing.
"""
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.animation import FuncAnimation
import numpy as np
from typing import Dict, List, Tuple, Optional

from grid import MicrofluidicGrid, Droplet
from collision import CollisionDetector


class MicrofluidicVisualizer:
    """Visualizes the microfluidic grid and droplet movements."""

    # Color palette for droplets
    COLORS = [
        '#FF6B6B',  # Red
        '#4ECDC4',  # Teal
        '#45B7D1',  # Blue
        '#FFA07A',  # Light Salmon
        '#98D8C8',  # Mint
        '#F7DC6F',  # Yellow
        '#BB8FCE',  # Purple
        '#85C1E2',  # Sky Blue
    ]

    def __init__(self, grid: MicrofluidicGrid, droplets: List[Droplet], solution: Dict[Droplet, List[Tuple[int, int]]]):
        self.grid = grid
        self.droplets = droplets
        self.solution = solution
        self.max_time = max(len(path) for path in solution.values()) if solution else 0

        # Assign colors to droplets
        self.droplet_colors = {}
        for i, droplet in enumerate(droplets):
            self.droplet_colors[droplet.id] = self.COLORS[i % len(self.COLORS)]

    def plot_static(self, title: str = "Microfluidic Grid with Droplet Paths", figsize=(12, 10)):
        fig, ax = plt.subplots(figsize=figsize)

        # Draw grid
        ax.set_xlim(-0.5, self.grid.width - 0.5)
        ax.set_ylim(-0.5, self.grid.height - 0.5)
        ax.set_aspect('equal')
        ax.grid(True, alpha=0.3)

        # Draw obstacles
        for obs in self.grid.obstacles:
            rect = patches.Rectangle((obs[0] - 0.4, obs[1] - 0.4), 0.8, 0.8,
                                     linewidth=2, edgecolor='black', facecolor='gray', alpha=0.5)
            ax.add_patch(rect)

        # Draw paths
        for droplet, path in self.solution.items():
            color = self.droplet_colors[droplet.id]
            x_coords = [p[0] for p in path]
            y_coords = [p[1] for p in path]

            # Draw path line
            ax.plot(x_coords, y_coords, color=color, alpha=0.4, linewidth=2, label=f"Droplet {droplet.id}")

            # Draw start position
            ax.plot(droplet.start[0], droplet.start[1], 'o', color=color, markersize=10, markeredgecolor='black', markeredgewidth=2)

            # Draw end position
            ax.plot(droplet.goal[0], droplet.goal[1], 's', color=color, markersize=10, markeredgecolor='black', markeredgewidth=2)

        ax.set_xlabel("X coordinate")
        ax.set_ylabel("Y coordinate")
        ax.set_title(title)
        ax.legend(loc='best', fontsize=8)
        plt.tight_layout()
        return fig, ax

    def animate(self, figsize=(12, 10), interval=500, save_path: Optional[str] = None):
        fig, ax = plt.subplots(figsize=figsize)

        # Initialize plot
        ax.set_xlim(-0.5, self.grid.width - 0.5)
        ax.set_ylim(-0.5, self.grid.height - 0.5)
        ax.set_aspect('equal')
        ax.grid(True, alpha=0.3)

        # Draw obstacles
        for obs in self.grid.obstacles:
            rect = patches.Rectangle((obs[0] - 0.4, obs[1] - 0.4), 0.8, 0.8,
                                     linewidth=2, edgecolor='black', facecolor='gray', alpha=0.5)
            ax.add_patch(rect)

        # Draw goal positions
        for droplet in self.droplets:
            ax.plot(droplet.goal[0], droplet.goal[1], 's', color='lightgray', markersize=12, alpha=0.5)

        # Scatter plots for droplets
        scatter = {}
        for droplet in self.droplets:
            scatter[droplet.id] = ax.scatter([], [], s=200, c=self.droplet_colors[droplet.id],
                                            edgecolors='black', linewidth=2, zorder=5)

        # Text annotations
        time_text = ax.text(0.02, 0.95, '', transform=ax.transAxes, fontsize=12)
        collision_text = ax.text(0.02, 0.90, '', transform=ax.transAxes, fontsize=10, color='red')

        # Path trails (optional)
        path_lines = {}
        for droplet in self.droplets:
            path_lines[droplet.id] = ax.plot([], [], color=self.droplet_colors[droplet.id],
                                            alpha=0.3, linewidth=1)[0]

        def update(frame):
            time_text.set_text(f"Time: {frame}")

            # Update droplet positions
            for droplet in self.droplets:
                if frame < len(self.solution[droplet]):
                    pos = self.solution[droplet][frame]
                    scatter[droplet.id].set_offsets([[pos[0], pos[1]]])

                    # Update path trail
                    path = self.solution[droplet][:frame + 1]
                    x_coords = [p[0] for p in path]
                    y_coords = [p[1] for p in path]
                    path_lines[droplet.id].set_data(x_coords, y_coords)

            # Check for collisions at this time
            collision = self._check_collision_at_time(frame)
            if collision:
                collision_text.set_text(f"COLLISION: Droplet {collision.droplet_a.id} and {collision.droplet_b.id} at {collision.location}")
            else:
                collision_text.set_text("")

            ax.set_title(f"Microfluidic Droplet Routing - Time Step {frame}")
            return list(scatter.values()) + list(path_lines.values()) + [time_text, collision_text]

        # Create animation
        anim = FuncAnimation(fig, update, frames=self.max_time, interval=interval, blit=True, repeat=True)

        if save_path:
            print(f"Saving animation to {save_path}...")
            anim.save(save_path, writer='ffmpeg', fps=2)
            print("Animation saved!")

        return fig, anim

    def _check_collision_at_time(self, t):
        """Check if any collision occurs at time t."""
        positions = {}
        for droplet, path in self.solution.items():
            if t < len(path):
                pos = path[t]
                if pos not in positions:
                    positions[pos] = []
                positions[pos].append(droplet)

        for pos, droplets in positions.items():
            if len(droplets) > 1:
                # There's a collision
                from collision import Collision
                return Collision(
                    droplet_a=droplets[0],
                    droplet_b=droplets[1],
                    time=t,
                    type='vertex',
                    location=pos
                )
        return None

    def show_statistics(self):
        """Display statistics about the solution."""
        print("\n" + "="*60)
        print("VISUALIZATION STATISTICS")
        print("="*60)

        max_time = self.max_time
        print(f"Total time steps: {max_time}")
        print(f"Number of droplets: {len(self.droplets)}")

        # Calculate path lengths
        print(f"\nPath lengths:")
        for droplet, path in self.solution.items():
            print(f"  Droplet {droplet.id}: {len(path)} steps")

        # Identify busy areas
        print(f"\nMost visited positions (top 5):")
        position_visits = {}
        for droplet, path in self.solution.items():
            for pos in path:
                position_visits[pos] = position_visits.get(pos, 0) + 1

        sorted_positions = sorted(position_visits.items(), key=lambda x: x[1], reverse=True)
        for pos, visits in sorted_positions[:5]:
            print(f"  {pos}: {visits} visits")

        print("="*60 + "\n")


def create_comparison_figure(grid: MicrofluidicGrid, droplets: List[Droplet],
                            solution: Dict[Droplet, List[Tuple[int, int]]], figsize=(14, 6)):
   
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=figsize)

    colors = {}
    color_palette = MicrofluidicVisualizer.COLORS
    for i, droplet in enumerate(droplets):
        colors[droplet.id] = color_palette[i % len(color_palette)]

    # Initial state
    ax1.set_xlim(-0.5, grid.width - 0.5)
    ax1.set_ylim(-0.5, grid.height - 0.5)
    ax1.set_aspect('equal')
    ax1.grid(True, alpha=0.3)
    ax1.set_title("Initial State (t=0)")

    for obs in grid.obstacles:
        rect = patches.Rectangle((obs[0] - 0.4, obs[1] - 0.4), 0.8, 0.8,
                                 linewidth=2, edgecolor='black', facecolor='gray', alpha=0.5)
        ax1.add_patch(rect)

    for droplet in droplets:
        ax1.plot(droplet.start[0], droplet.start[1], 'o', color=colors[droplet.id],
                markersize=12, markeredgecolor='black', markeredgewidth=2, label=f"D{droplet.id}")

    ax1.legend(loc='best', fontsize=8)

    # Final state
    ax2.set_xlim(-0.5, grid.width - 0.5)
    ax2.set_ylim(-0.5, grid.height - 0.5)
    ax2.set_aspect('equal')
    ax2.grid(True, alpha=0.3)
    max_time = max(len(path) for path in solution.values())
    ax2.set_title(f"Final State (t={max_time})")

    for obs in grid.obstacles:
        rect = patches.Rectangle((obs[0] - 0.4, obs[1] - 0.4), 0.8, 0.8,
                                 linewidth=2, edgecolor='black', facecolor='gray', alpha=0.5)
        ax2.add_patch(rect)

    for droplet, path in solution.items():
        final_pos = path[-1]
        ax2.plot(final_pos[0], final_pos[1], 's', color=colors[droplet.id],
                markersize=12, markeredgecolor='black', markeredgewidth=2, label=f"D{droplet.id}")

    ax2.legend(loc='best', fontsize=8)
    plt.tight_layout()
    return fig
