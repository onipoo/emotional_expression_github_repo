
import random
import matplotlib.pyplot as plt
import numpy as np

# --- シミュレーションパラメータ ---
HOST_POPULATION_SIZE = 500  # 宿主の個体数
PARASITE_POPULATION_SIZE = 5000 # 寄生体の個体数
GENOME_LENGTH = 5 # 遺伝子の長さ（単純化のため短くする）
MUTATION_RATE_HOST = 0.01  # 宿主の突然変異率
MUTATION_RATE_PARASITE = 0.05 # 寄生体の突然変異率（宿主より速く進化する）
REPRODUCTION_COST_SEXUAL = 0.0 # 有性生殖のコスト
NUM_GENERATIONS = 150  # 世代数
INITIAL_SEXUAL_RATIO = 0.5  # 宿主の初期の有性生殖の割合

class Host:
    """宿主エージェント"""
    def __init__(self, genome=None, strategy=None):
        if genome is None:
            self.genome = [random.randint(0, 100) for _ in range(GENOME_LENGTH)]
        else:
            self.genome = genome
        
        if strategy is None:
            self.strategy = 1 if random.random() < INITIAL_SEXUAL_RATIO else 0 # 0:無性, 1:有性
        else:
            self.strategy = strategy

    def mutate(self):
        if random.random() < MUTATION_RATE_HOST:
            self.genome[random.randint(0, GENOME_LENGTH - 1)] += random.randint(-1, 1)
        if random.random() < MUTATION_RATE_HOST / 10:
            self.strategy = 1 - self.strategy

    def reproduce_asexually(self):
        child = Host(self.genome[:], self.strategy)
        child.mutate()
        return child

    def reproduce_sexually(self, partner):
        # 遺伝子を交叉
        child_genome = [self.genome[i] if random.random() > 0.5 else partner.genome[i] for i in range(GENOME_LENGTH)]
        child = Host(child_genome, self.strategy)
        child.mutate()
        return child

class Parasite:
    """寄生体エージェント"""
    def __init__(self, genome=None):
        if genome is None:
            self.genome = [random.randint(0, 100) for _ in range(GENOME_LENGTH)]
        else:
            self.genome = genome

    def mutate(self):
        if random.random() < MUTATION_RATE_PARASITE:
            self.genome[random.randint(0, GENOME_LENGTH - 1)] += random.randint(-1, 1)

    def reproduce(self):
        child = Parasite(self.genome[:])
        child.mutate()
        return child

def run_red_queen_simulation():
    # --- 初期化 ---
    hosts = [Host() for _ in range(HOST_POPULATION_SIZE)]
    parasites = [Parasite() for _ in range(PARASITE_POPULATION_SIZE)]

    # データ記録用
    sexual_ratio_history = []
    avg_host_fitness_history = []

    # --- 世代ループ ---
    for generation in range(NUM_GENERATIONS):
        # 1. 宿主の適応度を計算
        host_fitness_scores = []
        # 宿主のゲノム（鍵穴）の多様性を事前に計算
        host_genomes = [tuple(h.genome) for h in hosts]
        
        for host in hosts:
            # 寄生体がどれだけこの宿主に感染できるか
            infection_count = sum(1 for p in parasites if p.genome == host.genome)
            # 感染が少ないほど適応度が高い
            fitness = 1 / (1 + infection_count)
            
            if host.strategy == 1:
                fitness -= REPRODUCTION_COST_SEXUAL
            
            host_fitness_scores.append(max(0, fitness))

        # 2. 宿主の次世代を生成
        total_host_fitness = sum(host_fitness_scores)
        if total_host_fitness == 0:
            print(f"Generation {generation}: Host population collapsed.")
            break
        
        repro_probs = [f / total_host_fitness for f in host_fitness_scores]
        new_hosts = []
        sexual_hosts = [h for h, f in zip(hosts, host_fitness_scores) if h.strategy == 1 and f > 0]
        
        while len(new_hosts) < HOST_POPULATION_SIZE:
            parent1 = random.choices(hosts, weights=repro_probs)[0]
            if parent1.strategy == 0: # 無性生殖
                new_hosts.append(parent1.reproduce_asexually())
            else: # 有性生殖
                # パートナーも適応度に基づいて選択する
                sexual_hosts_with_fitness = [(h, f) for h, f in zip(hosts, host_fitness_scores) if h.strategy == 1 and f > 0]
                
                if len(sexual_hosts_with_fitness) > 1:
                    sexual_partners = [item[0] for item in sexual_hosts_with_fitness]
                    partner_weights = [item[1] for item in sexual_hosts_with_fitness]
                    
                    # 2番目の親も適応度に応じて選択
                    parent2 = random.choices(sexual_partners, weights=partner_weights)[0]
                    
                    # 自分自身との交配を避ける（個体数が2以上の場合）
                    if parent1 == parent2:
                        parent2 = random.choices(sexual_partners, weights=partner_weights)[0]

                    new_hosts.append(parent1.reproduce_sexually(parent2))
                else: # 適切なパートナーが見つからない
                    continue
        hosts = new_hosts

        # 3. 寄生体の適応度を計算
        parasite_fitness_scores = []
        host_genome_counts = {genome: host_genomes.count(genome) for genome in set(host_genomes)}

        for parasite in parasites:
            # この寄生体がどれだけ宿主に感染できるか
            fitness = host_genome_counts.get(tuple(parasite.genome), 0)
            parasite_fitness_scores.append(fitness)

        # 4. 寄生体の次世代を生成
        total_parasite_fitness = sum(parasite_fitness_scores)
        if total_parasite_fitness == 0: # 感染できる宿主がいない
            # 全員がランダムに生き残る
            new_parasites = [p.reproduce() for p in random.choices(parasites, k=PARASITE_POPULATION_SIZE)]
        else:
            repro_probs = [f / total_parasite_fitness for f in parasite_fitness_scores]
            new_parasites = [p.reproduce() for p in random.choices(parasites, weights=repro_probs, k=PARASITE_POPULATION_SIZE)]
        parasites = new_parasites

        # 5. データを記録
        sexual_ratio = sum(1 for h in hosts if h.strategy == 1) / HOST_POPULATION_SIZE
        sexual_ratio_history.append(sexual_ratio)
        avg_host_fitness_history.append(sum(host_fitness_scores) / HOST_POPULATION_SIZE)

        if (generation + 1) % 10 == 0:
            print(f"Generation {generation + 1}/{NUM_GENERATIONS} - Sexual Ratio: {sexual_ratio:.2f}")

    return sexual_ratio_history, avg_host_fitness_history

def plot_results(sexual_ratio, avg_fitness):
    fig, ax1 = plt.subplots(figsize=(12, 6))
    ax1.set_xlabel("Generation")
    ax1.set_ylabel("Proportion of Sexual Reproduction", color="blue")
    ax1.plot(sexual_ratio, color="blue", label="Sexual Reproduction Ratio")
    ax1.tick_params(axis="y", labelcolor="blue")
    ax1.set_ylim(0, 1)
    ax1.hlines(0.5, 0, NUM_GENERATIONS, colors='red', linestyles='--', label='50% Mark')

    ax2 = ax1.twinx()
    ax2.set_ylabel("Average Host Fitness", color="green")
    ax2.plot(avg_fitness, color="green", linestyle="--", label="Average Fitness")
    ax2.tick_params(axis="y", labelcolor="green")
    
    fig.suptitle("Red Queen Hypothesis: Evolution of Sex")
    fig.tight_layout()
    plt.savefig("red_queen_simulation.png")
    plt.show()

if __name__ == "__main__":
    sexual_ratio, avg_fitness = run_red_queen_simulation()
    plot_results(sexual_ratio, avg_fitness)
