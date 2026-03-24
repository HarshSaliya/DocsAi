import pandas as pd

df = pd.read_csv("media/csv/matches.csv")
player = "F du Plessis"
team_a = "Royal Challengers Bangalore"
team_b = "Chennai Super Kings"

match = df[
    (df["player_of_match"] == player) &
    (
        ((df["team1"] == team_a) & (df["team2"] == team_b)) |
        ((df["team1"] == team_b) & (df["team2"] == team_a))
    )
]

print(match[["id", "date", "team1", "team2", "winner", "result", "result_margin", "target_runs"]])