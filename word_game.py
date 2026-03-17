import typer
import random
import os
import csv
import glob
from datetime import datetime
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.prompt import Prompt
from rich import print as rprint

app = typer.Typer()
console = Console()

DATA_FILE = "irrg_verbs.txt"
MISTAKES_DIR = "mistakes"

# List of encouragement messages with emojis
ENCOURAGEMENT_MESSAGES = [
    "Don't worry, mistakes help you get stronger! 💪",
    "Keep going, you're doing great! 🌟",
    "Nog even volhouden!",
    "Dutch is hard, but you are smarter! 🧠",
    "You'll get it right next time! 🚀",
    "Geef niet op! 🔥",
    "Practice makes perfect. ✨",
    "Kom op, je kunt het! 👊",
    "Stay focused, you've got this. 🎯",
    "Fouten maken mag! 🌈"
]

# Sample data
DEFAULT_DATA = [
    "bakken\tbakte\tbakten\tgebakken\thebben",
    "beginnen\tbegon\tbegonnen\tbegonnen\tzijn",
    "begrijpen\tbegreep\tbegrepen\tbegrepen\thebben",
]

def ensure_data_file():
    if not os.path.exists(DATA_FILE):
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            for line in DEFAULT_DATA:
                f.write(line + "\n")
        rprint(f"[yellow]⚠ {DATA_FILE} was missing. Created with sample data.[/yellow]")

def load_verbs():
    ensure_data_file()
    verb_list = []
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        for line in f:
            fields = line.strip().split('\t')
            if len(fields) >= 5:
                verb_list.append(fields)
    return verb_list

def load_mistakes_interactive():
    """
    Lists the latest 5 mistake files and asks the user to choose one.
    Returns the set of infinitives from that file.
    """
    if not os.path.exists(MISTAKES_DIR):
        return set()
    
    # 1. Find all CSV files
    csv_files = glob.glob(os.path.join(MISTAKES_DIR, "*.csv"))
    
    if not csv_files:
        return set()

    # 2. Sort by modification time (newest first)
    csv_files.sort(key=os.path.getmtime, reverse=True)

    # 3. Take top 5
    latest_files = csv_files[:5]

    # 4. Display Menu
    rprint("\n[bold cyan]Select a past session to retry:[/bold cyan]")
    for i, file_path in enumerate(latest_files):
        # Format the filename to be more readable or just show filename
        filename = os.path.basename(file_path)
        # Get timestamp from file metadata for a cleaner look
        mod_time = datetime.fromtimestamp(os.path.getmtime(file_path)).strftime("%Y-%m-%d %H:%M")
        rprint(f"  [green]{i+1}.[/green] {filename} [dim]({mod_time})[/dim]")

    # 5. Get User Choice
    choices = [str(i+1) for i in range(len(latest_files))]
    selection = Prompt.ask("\nChoose file number", choices=choices, default="1")
    
    selected_file = latest_files[int(selection) - 1]
    rprint(f"[dim]Loading mistakes from: {os.path.basename(selected_file)}[/dim]")

    # 6. Load Data from selected file
    missed_infinitives = set()
    with open(selected_file, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if "infinitive" in row:
                missed_infinitives.add(row["infinitive"])
                
    return missed_infinitives

def check_answer(
    label: str, 
    user_input: str, 
    correct_answer: str, 
    infinitive_display: str,
) -> tuple[int, dict]:
    """
    Checks answer and returns (points, mistake_dict_or_None).
    """
    u_in = user_input.strip().lower()
    c_ans = correct_answer.strip().lower()

    u_in_clean = u_in.replace(" ", "")
    c_ans_clean = c_ans.replace(" ", "")

    if "," in c_ans_clean:
        options = c_ans_clean.split(",")
        is_correct = u_in_clean in options or u_in_clean == c_ans_clean
    else:
        is_correct = u_in_clean == c_ans_clean

    if is_correct:
        rprint(f"[green]✔ Correct![/green]")
        return 1, None
    else:
        rprint(f"[red]✘ Incorrect.[/red] Expected: [bold]{correct_answer}[/bold]")
        
        # --- Random Encouragement with Emojis ---
        msg = random.choice(ENCOURAGEMENT_MESSAGES)
        rprint(f"[italic cyan]→ {msg}[/italic cyan]")
        # ---------------------------------------

        mistake_entry = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "infinitive": infinitive_display,
            "category": label.split("(")[0].strip(),
            "user_input": user_input,
            "correct_answer": correct_answer
        }
        return 0, mistake_entry

def save_mistakes_to_file(mistakes: list):
    """
    Saves mistakes to a unique timestamped file inside the mistakes directory.
    """
    if not mistakes:
        return

    # Ensure directory exists
    os.makedirs(MISTAKES_DIR, exist_ok=True)
    
    # Generate timestamped filename: mistakes_YYYY-MM-DD_HH-MM-SS.csv
    timestamp_str = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    filename = f"mistakes_{timestamp_str}.csv"
    filepath = os.path.join(MISTAKES_DIR, filename)
    
    with open(filepath, mode='w', newline='', encoding='utf-8') as file:
        writer = csv.DictWriter(file, fieldnames=["timestamp", "infinitive", "category", "user_input", "correct_answer"])
        writer.writeheader()
        writer.writerows(mistakes)
    
    rprint(f"[dim]Mistakes saved to {filepath}[/dim]")

@app.command()
def start(
    limit: int = typer.Option(None, help="Limit the number of verbs to practice."),
    shuffle: bool = typer.Option(True, help="Shuffle the list before starting."),
    retry: bool = typer.Option(False, "--retry", "-r", help="Select a previous mistake file to practice."),
    test: bool = typer.Option(False, "--test", help="Run in test mode with sample data.")
):
    # --- SETUP DATA ---
    if test:
        rprint("[yellow]⚠ Running in TEST MODE with sample data.[/yellow]")
        all_verbs = [line.split('\t') for line in DEFAULT_DATA]
    else:
        all_verbs = load_verbs()
    
    if retry:
        # --- CHANGED: Interactive Selection ---
        previous_mistakes = load_mistakes_interactive()
        
        if not previous_mistakes:
            rprint("[bold yellow]No past mistakes found (or directory empty). Starting normal mode...[/bold yellow]")
            verbs = all_verbs
        else:
            # Filter the main list
            verbs = [v for v in all_verbs if f"{v[0]}: {v[-1]}" in previous_mistakes]
            rprint(f"[bold yellow]RETRY MODE ACTIVE:[/bold yellow] Practicing {len(verbs)} verbs from selected session.")
    else:
        verbs = all_verbs

    if not verbs:
        rprint("[red]No verbs found to practice.[/red]")
        return

    if shuffle:
        random.shuffle(verbs)
    if limit:
        verbs = verbs[:limit]

    total_count_verbs = len(verbs)
    
    # --- Use Environment Variable for Name ---
    student_name = os.getenv("STUDENT_NAME", "Amity")
    
    rprint(Panel(f"[bold cyan]Welcome back {student_name}, time to study Dutch 🇳🇱[/bold cyan]\nVerbs in queue: {total_count_verbs}", border_style="cyan"))

    # Global Session Trackers
    global_score = 0
    global_questions_count = 0
    global_mistakes = []

    try:
        # --- VERB LOOP ---
        for index, verb_data in enumerate(verbs):
            infinitive_display = f"{verb_data[0]}: {verb_data[-1]}"
            
            # Prepare questions list
            text_questions = [
                ("Past Singular (ik ...)", verb_data[1]),
                ("Past Plural   (wij ...)", verb_data[2]),
                ("Participle    (ik ...)", verb_data[3]),
            ]
            text_questions = [q for q in text_questions if q[1] != '-------']

            correct_aux = verb_data[4]
            has_aux = (correct_aux != '-------')

            is_first_attempt = True
            
            # --- ATTEMPT LOOP (Retry Logic) ---
            while True:
                # Local trackers for this specific attempt
                current_attempt_mistakes = []
                current_attempt_score = 0
                current_attempt_q_count = 0

                rprint("\n" + "-"*40)
                status_suffix = "" if is_first_attempt else " [bold yellow](RETRY - No Score)[/bold yellow]"
                rprint(f"Infinitive: [bold yellow]{infinitive_display.capitalize()}[/bold yellow] [dim]({index + 1}/{total_count_verbs})[/dim]{status_suffix}")

                # 1. Ask Text Questions
                for label, correct_val in text_questions:
                    user_ans = typer.prompt(label)
                    points, mistake = check_answer(label, user_ans, correct_val, infinitive_display)
                    
                    current_attempt_score += points
                    current_attempt_q_count += 1
                    if mistake:
                        current_attempt_mistakes.append(mistake)

                # 2. Ask Aux Question
                if has_aux:
                    rprint("[bold cyan]Auxiliary:[/bold cyan]")
                    rprint("  [green]1.[/green] hebben")
                    rprint("  [green]2.[/green] zijn")
                    rprint("  [green]3.[/green] hebben & zijn")
                    
                    choice = Prompt.ask("Select", choices=["1", "2", "3"], show_choices=False)
                    mapping = {"1": "hebben", "2": "zijn", "3": "hebben,zijn"}
                    user_ans_str = mapping[choice]
                    
                    points, mistake = check_answer("Auxiliary", user_ans_str, correct_aux, infinitive_display)
                    
                    current_attempt_score += points
                    current_attempt_q_count += 1
                    if mistake:
                        current_attempt_mistakes.append(mistake)

                # --- SCORE LOGIC ---
                if is_first_attempt:
                    global_score += current_attempt_score
                    global_questions_count += current_attempt_q_count
                    global_mistakes.extend(current_attempt_mistakes)
                    
                    rprint(f"[dim]Running Score: {global_score}/{global_questions_count}[/dim]")

                # --- RETRY DECISION ---
                if len(current_attempt_mistakes) > 0:
                    should_retry = Prompt.ask("\n[bold yellow]Mistakes made. Try this verb again?[/bold yellow]", choices=["y", "n"], default="n")
                    if should_retry == "n":
                        break 
                    else:
                        is_first_attempt = False 
                        rprint("\n[dim]--- Restarting verb ---[/dim]")
                else:
                    break 

            # --- END OF VERB LOGIC ---
            verbs_left = total_count_verbs - (index + 1)
            if verbs_left > 0:
                rprint(f"[dim italic]... {verbs_left} verb(s) remaining ...[/dim italic]")

    except KeyboardInterrupt:
        rprint("\n[yellow]Drill interrupted by user.[/yellow]")

    # --- FINAL REPORT ---
    rprint("\n")
    table = Table(title="Final Results")
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="magenta")
    table.add_row("Verbs Practiced", str(len(verbs)))
    table.add_row("Total Questions", str(global_questions_count))
    table.add_row("Final Score", f"{global_score}/{global_questions_count}")
    
    if global_questions_count > 0:
        percentage = (global_score / global_questions_count) * 100
        color = "green" if percentage >= 80 else "yellow" if percentage >= 50 else "red"
        table.add_row("Accuracy", f"[{color}]{percentage:.1f}%[/{color}]")
    
    console.print(table)

    if global_mistakes:
        rprint("\n[bold red]Review Your Mistakes (First Attempts Only):[/bold red]")
        mistake_table = Table(show_header=True, header_style="bold red")
        mistake_table.add_column("Verb")
        mistake_table.add_column("Category")
        mistake_table.add_column("You Said")
        mistake_table.add_column("Correct")

        for m in global_mistakes:
            mistake_table.add_row(
                m['infinitive'], 
                m['category'], 
                f"[red]{m['user_input']}[/red]", 
                f"[green]{m['correct_answer']}[/green]"
            )
        
        console.print(mistake_table)
        save_mistakes_to_file(global_mistakes)
    else:
        if global_questions_count > 0:
            rprint("\n[bold green]Perfect score! No new mistakes saved.[/bold green]")

if __name__ == "__main__":
    app()