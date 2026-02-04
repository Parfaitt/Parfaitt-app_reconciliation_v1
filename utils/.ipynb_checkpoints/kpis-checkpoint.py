def compute_kpis(df):
    total = df["Montant"].sum()
    count = len(df)
    success = (df["Statut"] == "SUCCESS").sum()

    return {
        "transactions": count,
        "success": success,
        "taux_succes": round((success / count) * 100, 2) if count else 0,
        "volume": total
    }
