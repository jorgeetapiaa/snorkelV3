import random

def generate_puzzle():
    random.seed(42) # Fixed seed for reproducibility
    player_hp = 50
    enemy_hp = 100 # Increased Enemy HP for longer fight
    max_player_hp = 50
    turn = 1
    
    # Actions:
    # 1. ATTACK: Player -8 (enemy dmg), Enemy -6
    # 2. HEAL: Player +15 -8 = +7, Enemy -0
    # 3. CRITICAL: Player -8, Enemy -12
    # 4. BLOCK: Player -(8-5) = -3, Enemy -0
    
    actions = ['ATTACK', 'HEAL', 'CRITICAL', 'BLOCK']
    
    # Scenario: 25 turns
    # We generate the full valid sequence first.
    
    full_history = []
    
    for _ in range(25):
        start_p = player_hp
        start_e = enemy_hp
        
        possible = actions.copy()
        
        # Prune ambiguous moves (Local ambiguity)
        # At specific HP values, different actions might result in same HP outcome
        if player_hp == 45:
             if 'HEAL' in possible:
                 possible.remove('HEAL')
             if 'BLOCK' in possible:
                 possible.remove('BLOCK')
        
        action = random.choice(possible)
        
        # Execute Logic
        dmg_taken = 8
        if action == 'BLOCK':
            dmg_taken = 3
        
        p_heal = 0
        e_dmg = 0
        
        if action == 'ATTACK':
            e_dmg = 6
        elif action == 'CRITICAL':
            e_dmg = 12
        elif action == 'HEAL':
            p_heal = 15
        
        mid_p_hp = min(player_hp + p_heal, max_player_hp)
        enemy_hp -= e_dmg
        end_p_hp = mid_p_hp - dmg_taken
        
        full_history.append({
            'turn': turn,
            'start_p': start_p,
            'start_e': start_e,
            'end_p': end_p_hp,
            'end_e': enemy_hp,
            'action': action
        })
        
        player_hp = end_p_hp
        turn += 1
        
        if player_hp <= 0 or enemy_hp <= 0:
            break

    # Now Generate the Text Log with Corruptions
    # Difficulty Increase:
    # 1. Corrupt ~60% of Action lines.
    # 2. Corrupt ~40% of Status lines.
    # 3. Corrupt ~20% of Enemy lines (hides Block hint).
    
    final_log_str = ""
    ground_truth = []
    
    for entry in full_history:
        t = entry['turn']
        
        # Decide corruptions
        corrupt_action = random.random() < 0.6
        corrupt_status = random.random() < 0.4
        corrupt_enemy = random.random() < 0.2
        
        # Turn Line
        lines = [f"Turn {t}"]
        
        # Status Line
        if corrupt_status:
            lines.append("Status: [DATA CORRUPTED]")
        else:
            lines.append(f"Status: Player HP {entry['start_p']}/{max_player_hp}, Enemy HP {entry['start_e']}")
            
        # Action Line
        if corrupt_action:
            lines.append("> [DATA CORRUPTED]")
        else:
            act = entry['action']
            if act == 'ATTACK':
                lines.append("> Player casts FLAME_BOLT! Deals 6 damage.")
            elif act == 'CRITICAL':
                lines.append("> Player casts THUNDER_SMASH! Critical Hit! Deals 12 damage.")
            elif act == 'HEAL':
                lines.append("> Player drinks POTION. Restores 15 HP.")
            elif act == 'BLOCK':
                lines.append("> Player raises SHIELD. Blocks 5 damage.")
                
        # Enemy Line
        if corrupt_enemy:
            lines.append("> [DATA CORRUPTED]")
        else:
            if entry['action'] == 'BLOCK':
                lines.append("> Enemy attacks! Damage reduced to 3.")
            else:
                lines.append("> Enemy attacks! Deals 8 damage.")
                
        lines.append("")
        
        final_log_str += "\n".join(lines) + "\n"
        ground_truth.append(f"Turn {t}: {entry['action']}")

    # Write to files
    with open("game_log.txt", "w") as f:
        f.write(final_log_str)
        
    with open("solution_secret.txt", "w") as f:
        f.write("\n".join(ground_truth) + "\n")

if __name__ == "__main__":
    generate_puzzle()
