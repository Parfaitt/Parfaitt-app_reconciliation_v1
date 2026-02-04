import plotly.express as px

def status_pie(df):
    return px.pie(
        df,
        values="Montant",
        names="Statut",
        hole=0.4,
        title="Répartition par statut"
    )
