import streamlit as st
from datetime import datetime

def metric_card(title, value, color, icon=None):
    """Crée une carte de métrique améliorée"""
    icon_html = f"<span style='font-size: 1.5rem; margin-right: 8px;'>{icon}</span>" if icon else ""
    
    return f"""
    <div class='metric-card fade-in-up' style='animation-delay: {st.session_state.get('card_delay', 0)}s;'>
        <div style="display: flex; align-items: center; margin-bottom: 10px;">
            {icon_html}
            <h3 style="
                color: #555; 
                font-size: 0.95rem; 
                margin: 0;
                font-weight: 600;
                text-transform: uppercase;
                letter-spacing: 0.5px;
            ">{title}</h3>
        </div>
        <p style="
            color: #222; 
            font-size: 1.8rem; 
            font-weight: 800; 
            margin: 0;
            font-family: 'Inter', sans-serif;
            background: linear-gradient(135deg, {color}, #666);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
            line-height: 1.2;
        ">{value}</p>
    </div>
    """

def format_currency(amount, currency="XOF"):
    """Formate un montant en devise"""
    try:
        return f"{float(amount):,.0f} {currency}"
    except:
        return f"{amount} {currency}"

def format_percentage(value):
    """Formate un pourcentage"""
    try:
        return f"{float(value):.1f}%"
    except:
        return f"{value}%"

def calculate_reconciliation_rate(matched, total):
    """Calcule le taux de réconciliation"""
    if total > 0:
        return (matched / total) * 100
    return 0

def create_summary_stats(df):
    """Crée des statistiques récapitulatives"""
    if df.empty:
        return {}
    
    stats = {
        'total_transactions': len(df),
        'total_amount': df['Montant'].sum() if 'Montant' in df.columns else 0,
        'success_count': df[df['Statut'] == 'SUCCESS'].shape[0] if 'Statut' in df.columns else 0,
        'failed_count': df[df['Statut'] == 'FAILED'].shape[0] if 'Statut' in df.columns else 0,
        'pending_count': df[df['Statut'] == 'PENDING'].shape[0] if 'Statut' in df.columns else 0,
    }
    
    if stats['total_transactions'] > 0:
        stats['success_rate'] = (stats['success_count'] / stats['total_transactions']) * 100
        stats['avg_transaction'] = stats['total_amount'] / stats['total_transactions']
    else:
        stats['success_rate'] = 0
        stats['avg_transaction'] = 0
    
    return stats

def display_metrics_grid(stats):
    """Affiche une grille de métriques"""
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        st.markdown(metric_card(
            "Transactions Total", 
            f"{stats['total_transactions']:,}", 
            "#1E90FF", 
            "🔄"
        ), unsafe_allow_html=True)
    
    with col2:
        st.markdown(metric_card(
            "Montant Total", 
            f"{stats['total_amount']:,.0f} XOF", 
            "#2E8B57", 
            "💰"
        ), unsafe_allow_html=True)
    
    with col3:
        st.markdown(metric_card(
            "Transactions Succès", 
            f"{stats['success_count']:,}", 
            "#4CAF50", 
            "✅"
        ), unsafe_allow_html=True)
    
    with col4:
        st.markdown(metric_card(
            "Taux de Succès", 
            f"{stats['success_rate']:.1f}%", 
            "#FF9800", 
            "📈"
        ), unsafe_allow_html=True)
    
    with col5:
        st.markdown(metric_card(
            "Moyenne/Transaction", 
            f"{stats['avg_transaction']:,.0f} XOF", 
            "#9C27B0", 
            "📊"
        ), unsafe_allow_html=True)