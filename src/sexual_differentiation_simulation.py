
import numpy as np
import matplotlib.pyplot as plt
import random
from tqdm import tqdm

# --- シミュレーション定数 ---
INITIAL_POPULATION = 500         # 初期個体数
SIMULATION_ROUNDS = 200          # シミュレーションの総ラウンド数
REPRODUCTION_ENERGY = 100        # 各個体が繁殖に使える総エネルギー
SURVIVAL_THRESHOLD = 1.1         # 子が生存するために必要な配偶子の合計サイズ
MUTATION_RATE = 0.05             # 遺伝子の突然変異率
MUTATION_STRENGTH = 0.02         # 突然変異の変動幅
POPULATION_LIMIT = 2000          # 個体数の上限

# --- エージェントクラス ---
class Agent:
    """
    個々のエージェントを表すクラス。
    遺伝子として配偶子への投資サイズ（gamete_size）を持つ。
    """
    def __init__(self, gamete_size):
        # 配偶子サイズは0.01から1.0の間に制約
        self.gamete_size = np.clip(gamete_size, 0.01, 1.0)

    def produce_gametes(self, energy):
        """
        自身の遺伝子に基づき、配偶子を生産する。
        エネルギーを投資サイズで割ることで、生産できる配偶子の数が決まる。
        """
        if self.gamete_size <= 0:
            return []
        
        num_gametes = int(energy / self.gamete_size)
        return [self.gamete_size] * num_gametes

# --- シミュレーション本体 ---
def run_simulation():
    """
    シミュレーション全体を実行するメイン関数。
    「受精の競争」モデルを導入。
    """
    # 初期個体群を生成
    population = [Agent(gamete_size=0.5 + (random.random() - 0.5) * 0.2) for _ in range(INITIAL_POPULATION)]
    
    history = [] # 各ラウンドの配偶子サイズの分布を記録

    print("シミュレーションを開始します...")
    for round_num in tqdm(range(SIMULATION_ROUNDS)):
        
        # 生存可能な個体数が2未満になったら終了
        if len(population) < 2:
            print(f"ラウンド {round_num + 1} で個体数が少なくなりすぎたため、シミュレーションを終了します。")
            break

        # --- 1. 繁殖フェーズ ---
        random.shuffle(population)
        # 個体群をランダムに半分に分け、役割を決める
        egg_producers = population[:len(population)//2]
        sperm_producers = population[len(population)//2:]

        if not egg_producers or not sperm_producers:
            current_sizes = [agent.gamete_size for agent in population]
            history.append(current_sizes)
            continue

        # 「精子」側は、競争のための精子プールを作る
        sperm_pool = []  # {'size': float, 'parent': Agent} のリスト
        for agent in sperm_producers:
            gametes = agent.produce_gametes(REPRODUCTION_ENERGY)
            for gamete_size in gametes:
                sperm_pool.append({'size': gamete_size, 'parent': agent})

        # 精子プールが空なら繁殖不可
        if not sperm_pool:
            current_sizes = [agent.gamete_size for agent in population]
            history.append(current_sizes)
            continue

        new_population = []
        # 「卵」側は、自分の卵に対して受精の競争を行わせる
        for egg_producer in egg_producers:
            # 卵を生産
            produced_eggs = egg_producer.produce_gametes(REPRODUCTION_ENERGY)
            for egg_size in produced_eggs:
                # --- 2. 受精の競争フェーズ ---
                # 精子プール全体からランダムに1つの精子を選ぶ（数が多いほど有利）
                sperm = random.choice(sperm_pool)
                
                # --- 3. 生存選択フェーズ ---
                if (egg_size + sperm['size']) >= SURVIVAL_THRESHOLD:
                    # 子の遺伝子は両親の遺伝子の平均
                    parent1_gamete_size = egg_producer.gamete_size
                    parent2_gamete_size = sperm['parent'].gamete_size
                    child_gamete_size = (parent1_gamete_size + parent2_gamete_size) / 2
                    
                    # --- 4. 突然変異フェーズ ---
                    if random.random() < MUTATION_RATE:
                        mutation = (random.random() - 0.5) * 2 * MUTATION_STRENGTH
                        child_gamete_size += mutation
                    
                    new_population.append(Agent(child_gamete_size))

        population = new_population
        
        # 個体数が0になったらシミュレーション終了
        if not population:
            print(f"ラウンド {round_num + 1} で個体群が絶滅しました。")
            break
            
        # 個体数上限を超えた場合、ランダムに間引く
        if len(population) > POPULATION_LIMIT:
            population = random.sample(population, POPULATION_LIMIT)

        # 現在のラウンドの配偶子サイズ分布を記録
        current_sizes = [agent.gamete_size for agent in population]
        history.append(current_sizes)

    print("シミュレーションが完了しました。")
    return history

# --- 結果の可視化 ---
def plot_history(history):
    """
    シミュレーション結果の履歴をヒートマップで可視化する。
    """
    if not history:
        print("描画するデータがありません。")
        return

    print("結果をグラフに描画します...")
    plt.style.use('dark_background')
    fig, ax = plt.subplots(figsize=(12, 8))

    # 2Dヒストグラムを作成するためのデータを準備
    # X軸: ラウンド数, Y軸: 配偶子サイズ
    x = []
    y = []
    for i, sizes in enumerate(history):
        for size in sizes:
            x.append(i)
            y.append(size)

    # ヒートマップ（2Dヒストグラム）を描画
    # bins: X軸（ラウンド数）、Y軸（配偶子サイズの階級）の数
    # cmap: カラーマップ
    hist = ax.hist2d(x, y, bins=[SIMULATION_ROUNDS, 50], cmap='viridis', cmin=1)
    
    fig.colorbar(hist[3], ax=ax, label='Population Density')
    
    ax.set_title('Evolution of Gamete Size Strategy', fontsize=16)
    ax.set_xlabel('Simulation Round', fontsize=12)
    ax.set_ylabel('Gamete Size', fontsize=12)
    ax.set_ylim(0, 1.0) # Y軸の範囲を遺伝子の最小・最大に合わせる

    plt.tight_layout()
    
    # グラフをファイルに保存
    output_filename = 'gamete_size_evolution.png'
    plt.savefig(output_filename)
    print(f"グラフを '{output_filename}' として保存しました。")
    plt.close()


# --- メイン処理 ---
if __name__ == "__main__":
    simulation_history = run_simulation()
    plot_history(simulation_history)
