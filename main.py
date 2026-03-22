import matplotlib.pyplot as plt
from grid import MicrofluidicGrid, Droplet
from solver import MAPFSolver, analyze_solution
from visualization import MicrofluidicVisualizer, create_comparison_figure


def create_simple_scenario():
    """Create a simple test scenario with 3 droplets."""
    # Create a 10x10 grid
    grid = MicrofluidicGrid(width=10, height=10)

    # Create 3 droplets
    droplets = [
        Droplet(id=0, start=(1, 1), goal=(8, 8), color='red'),
        Droplet(id=1, start=(1, 8), goal=(8, 1), color='blue'),
        Droplet(id=2, start=(5, 5), goal=(5, 1), color='green'),
    ]

    return grid, droplets


def create_complex_scenario():
    """Create a more complex scenario with obstacles and more droplets."""
    grid = MicrofluidicGrid(width=15, height=15)

    # Add some obstacles (walls)
    for x in range(5, 10):
        grid.add_obstacle((x, 7))
    
    for y in range(3, 7):
        grid.add_obstacle((7, y))

    # Create 5 droplets
    droplets = [
        Droplet(id=0, start=(2, 2), goal=(12, 12), color='red'),
        Droplet(id=1, start=(2, 12), goal=(12, 2), color='blue'),
        Droplet(id=2, start=(12, 12), goal=(2, 2), color='green'),
        Droplet(id=3, start=(7, 2), goal=(7, 12), color='orange'),
        Droplet(id=4, start=(2, 7), goal=(12, 7), color='purple'),
    ]

    return grid, droplets


def create_high_throughput_scenario():
    """Create a high-throughput scenario with many droplets."""
    grid = MicrofluidicGrid(width=20, height=20)

    # Add some channel-like obstacles
    for x in range(0, 20, 3):
        for y in range(0, 20):
            if (x, y) != (0, 0) and (x, y) != (19, 19):
                # Skip start and end
                pass

    # Create many droplets in a grid pattern
    droplets = []
    droplet_id = 0
    
    # Input ports on left side
    for y in range(2, 18, 3):
        goal_y = 18 - y
        droplets.append(
            Droplet(id=droplet_id, start=(1, y), goal=(18, goal_y), color='auto')
        )
        droplet_id += 1

    return grid, droplets


def run_scenario(grid: MicrofluidicGrid, droplets: list, scenario_name: str):
    """Run a complete scenario and visualize the results."""
    print(f"\n{'='*60}")
    print(f"Running scenario: {scenario_name}")
    print(f"{'='*60}")
    print(f"Grid: {grid.width} x {grid.height}")
    print(f"Droplets: {len(droplets)}")
    print(f"Obstacles: {len(grid.obstacles)}")

    # Create solver
    solver = MAPFSolver(grid, droplets)

    # Solve
    print("\nSolving with CBS + A*...")
    success = solver.solve(max_time=100)

    if success:
        print(f"✓ Solution found in {solver.solve_time:.3f} seconds")

        # Print summary
        solver.print_solution_summary()

        # Analyze solution
        analyze_solution(solver)

        # Visualize
        solution = solver.get_solution()
        
        # Static visualization
        visualizer = MicrofluidicVisualizer(grid, droplets, solution)
        fig1, ax1 = visualizer.plot_static(title=f"{scenario_name} - All Paths")
        figure_name = scenario_name.lower().replace(' ', '_')
        plt.savefig(f"mapf_{figure_name}_paths.png", dpi=150, bbox_inches='tight')
        print(f"✓ Saved: mapf_{figure_name}_paths.png")
        
        # Comparison figure
        fig2 = create_comparison_figure(grid, droplets, solution)
        plt.savefig(f"mapf_{figure_name}_comparison.png", dpi=150, bbox_inches='tight')
        print(f"✓ Saved: mapf_{figure_name}_comparison.png")

        # Display statistics
        visualizer.show_statistics()

        return True
    else:
        print("✗ No solution found")
        return False


def main():
    print("\n" + "="*60)
    print("MULTI-AGENT PATHFINDING FOR MICROFLUIDIC SYSTEMS")
    print("Conflict-Based Search (CBS) + A* Search")
    print("="*60)

    # Scenario 1: Simple
    grid1, droplets1 = create_simple_scenario()
    run_scenario(grid1, droplets1, "Simple Scenario")

    # Scenario 2: Complex with obstacles
    grid2, droplets2 = create_complex_scenario()
    run_scenario(grid2, droplets2, "Complex Scenario with Obstacles")

    # Scenario 3: High throughput
    grid3, droplets3 = create_high_throughput_scenario()
    run_scenario(grid3, droplets3, "High Throughput Scenario")

    print("\n" + "="*60)
    print("VISUALIZATION")
    print("="*60)
    print("Figures have been saved as PNG files.")
    print("To view animations, uncomment the animation code in main()")
    print("="*60 + "\n")


def create_animated_demo():
    """Create an animated demonstration."""
    print("\nCreating animated demonstration...")
    
    grid, droplets = create_simple_scenario()
    solver = MAPFSolver(grid, droplets)
    
    if solver.solve(max_time=100):
        solution = solver.get_solution()
        visualizer = MicrofluidicVisualizer(grid, droplets, solution)
        
        fig, anim = visualizer.animate(interval=500)
        
        # Save animation if ffmpeg is available
        try:
            anim.save('mapf_animation.mp4', writer='ffmpeg', fps=2)
            print("✓ Saved: mapf_animation.mp4")
        except Exception as e:
            print(f"Could not save animation (ffmpeg not available): {e}")
        
        plt.show()


if __name__ == "__main__":
    main()