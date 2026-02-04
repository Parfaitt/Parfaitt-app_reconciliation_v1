
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

class GraphEnhancer:
    """Classe pour créer des graphiques améliorés"""
    
    def __init__(self, theme="plotly_white"):
        self.theme = theme
        self.color_palette = {
            'primary': '#023e8a',
            'secondary': '#03045e',
            'success': '#4CAF50',
            'warning': '#FF9800',
            'danger': '#F44336',
            'info': '#2196F3',
            'light': '#f8f9fa',
            'dark': '#212529'
        }
    
    def create_dashboard(self, dfpmt, df_filteredpmt):
        """Crée un dashboard complet avec plusieurs graphiques"""
        
        # Créer un subplot avec 4 graphiques
        fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=(
                '📈 Évolution Journalière',
                '🥧 Distribution par Statut',
                '🏆 Top 10 Marchands',
                '⏰ Performance par Heure'
            ),
            specs=[
                [{"secondary_y": True}, {"type": "pie"}],
                [{"type": "bar"}, {"type": "scatter"}]
            ],
            vertical_spacing=0.15,
            horizontal_spacing=0.15
        )
        
        # 1. Graphique d'évolution journalière
        daily_data = dfpmt.groupby('Date').agg(
            Montant=('Montant', 'sum'),
            Transactions=('Transaction ID', 'count'),
            Success_Rate=('Statut', lambda x: (x == 'SUCCESS').mean() * 100)
        ).reset_index()
        
        # Transactions (barres)
        fig.add_trace(
            go.Bar(
                x=daily_data['Date'], 
                y=daily_data['Transactions'],
                name="Transactions",
                marker_color=self.color_palette['primary'],
                opacity=0.7,
                hovertemplate="<b>%{x}</b><br>Transactions: %{y}<extra></extra>"
            ),
            row=1, col=1
        )
        
        # Montant (ligne)
        fig.add_trace(
            go.Scatter(
                x=daily_data['Date'], 
                y=daily_data['Montant'],
                name="Montant",
                yaxis="y2",
                line=dict(color=self.color_palette['success'], width=3),
                mode='lines+markers',
                hovertemplate="<b>%{x}</b><br>Montant: %{y:,.0f} XOF<extra></extra>"
            ),
            row=1, col=1,
            secondary_y=True
        )
        
        # 2. Distribution par statut (camembert)
        status_dist = dfpmt.groupby('Statut').agg(
            Count=('Transaction ID', 'count'),
            Amount=('Montant', 'sum')
        ).reset_index()
        
        colors_status = {
            'SUCCESS': self.color_palette['success'],
            'PENDING': self.color_palette['warning'],
            'FAILED': self.color_palette['danger']
        }
        
        status_colors = [colors_status.get(status, self.color_palette['info']) 
                        for status in status_dist['Statut']]
        
        fig.add_trace(
            go.Pie(
                labels=status_dist['Statut'],
                values=status_dist['Count'],
                hole=0.4,
                marker_colors=status_colors,
                textinfo='percent+label',
                textposition='inside',
                hovertemplate="<b>%{label}</b><br>Transactions: %{value}<br>Pourcentage: %{percent}<extra></extra>"
            ),
            row=1, col=2
        )
        
        # 3. Top 10 marchands
        if 'Merchant Name' in dfpmt.columns:
            top_merchants = dfpmt.groupby('Merchant Name').agg(
                Transactions=('Transaction ID', 'count'),
                Volume=('Montant', 'sum'),
                Success_Rate=('Statut', lambda x: (x == 'SUCCESS').mean() * 100)
            ).nlargest(10, 'Volume').reset_index()
            
            fig.add_trace(
                go.Bar(
                    x=top_merchants['Merchant Name'],
                    y=top_merchants['Volume'],
                    name="Volume",
                    marker_color=top_merchants['Success_Rate'],
                    marker_colorscale='Viridis',
                    text=top_merchants.apply(
                        lambda x: f"{x['Transactions']} trx<br>{x['Success_Rate']:.1f}%", 
                        axis=1
                    ),
                    textposition='outside',
                    hovertemplate="<b>%{x}</b><br>Volume: %{y:,.0f} XOF<br>Transactions: %{customdata[0]}<br>Taux succès: %{customdata[1]:.1f}%<extra></extra>",
                    customdata=top_merchants[['Transactions', 'Success_Rate']]
                ),
                row=2, col=1
            )
        
        # 4. Performance par heure
        if 'Created Date' in dfpmt.columns:
            dfpmt['Hour'] = pd.to_datetime(dfpmt['Created Date']).dt.hour
            hourly_data = dfpmt.groupby('Hour').agg(
                Transactions=('Transaction ID', 'count'),
                Volume=('Montant', 'sum'),
                Success_Rate=('Statut', lambda x: (x == 'SUCCESS').mean() * 100)
            ).reset_index()
            
            fig.add_trace(
                go.Scatter(
                    x=hourly_data['Hour'],
                    y=hourly_data['Success_Rate'],
                    name="Taux de Succès",
                    mode='lines+markers+text',
                    line=dict(color=self.color_palette['info'], width=3),
                    marker=dict(size=10),
                    text=hourly_data['Transactions'],
                    textposition='top center',
                    fill='tozeroy',
                    fillcolor='rgba(33, 150, 243, 0.1)',
                    hovertemplate="<b>Heure %{x}:00</b><br>Taux succès: %{y:.1f}%<br>Transactions: %{text}<extra></extra>"
                ),
                row=2, col=2
            )
        
        # Mise en page
        fig.update_layout(
            height=900,
            showlegend=True,
            template=self.theme,
            title_text="📊 Dashboard Analytique - Vue d'ensemble",
            title_font=dict(size=24, color=self.color_palette['primary']),
            hovermode="closest",
            plot_bgcolor='white',
            paper_bgcolor='white',
            font=dict(family="Inter, sans-serif")
        )
        
        # Configurer les axes
        fig.update_xaxes(title_text="Date", row=1, col=1)
        fig.update_yaxes(title_text="Nombre de Transactions", row=1, col=1)
        fig.update_yaxes(title_text="Montant (XOF)", secondary_y=True, row=1, col=1)
        fig.update_xaxes(title_text="Marchand", row=2, col=1, tickangle=45)
        fig.update_yaxes(title_text="Volume (XOF)", row=2, col=1)
        fig.update_xaxes(title_text="Heure de la journée", row=2, col=2)
        fig.update_yaxes(title_text="Taux de Succès (%)", row=2, col=2)
        
        return fig
    
    def create_heatmap_calendar(self, dfpmt):
        """Crée un heatmap calendrier"""
        if 'Date' not in dfpmt.columns:
            return None
        
        dfpmt['Date_dt'] = pd.to_datetime(dfpmt['Date'])
        dfpmt['Day'] = dfpmt['Date_dt'].dt.day
        dfpmt['Weekday'] = dfpmt['Date_dt'].dt.day_name(locale='fr')
        dfpmt['Month'] = dfpmt['Date_dt'].dt.month_name(locale='fr')
        
        heatmap_data = dfpmt.groupby(['Month', 'Weekday', 'Day']).agg(
            Transactions=('Transaction ID', 'count'),
            Amount=('Montant', 'sum'),
            Success_Rate=('Statut', lambda x: (x == 'SUCCESS').mean() * 100)
        ).reset_index()
        
        # Ordonner les jours de la semaine
        weekdays_fr = ['Lundi', 'Mardi', 'Mercredi', 'Jeudi', 'Vendredi', 'Samedi', 'Dimanche']
        heatmap_data['Weekday'] = pd.Categorical(heatmap_data['Weekday'], categories=weekdays_fr, ordered=True)
        
        fig = px.density_heatmap(
            heatmap_data,
            x='Weekday',
            y='Month',
            z='Amount',
            color_continuous_scale='Viridis',
            title="🗓️ Heatmap Calendrier - Volume des Transactions",
            labels={'Amount': 'Montant (XOF)', 'Weekday': 'Jour', 'Month': 'Mois'},
            template=self.theme,
            height=500
        )
        
        fig.update_layout(
            font=dict(family="Inter, sans-serif"),
            xaxis_title="Jour de la semaine",
            yaxis_title="Mois",
            coloraxis_colorbar_title="Montant (XOF)"
        )
        
        return fig
    
    def create_reconciliation_chart(self, matched, unmatched, total):
        """Crée un graphique de réconciliation"""
        labels = ['Matchées', 'Non-Matchées']
        values = [matched, unmatched]
        colors = [self.color_palette['success'], self.color_palette['danger']]
        
        fig = go.Figure(data=[go.Pie(
            labels=labels,
            values=values,
            hole=0.5,
            marker_colors=colors,
            textinfo='percent+value',
            textposition='inside',
            hovertemplate="<b>%{label}</b><br>Valeur: %{value}<br>Pourcentage: %{percent}<extra></extra>"
        )])
        
        fig.update_layout(
            title_text=f"📊 Réconciliation ({total} transactions)",
            title_font=dict(size=18, color=self.color_palette['primary']),
            showlegend=True,
            template=self.theme,
            height=400,
            annotations=[
                dict(
                    text=f"{matched/total*100:.1f}%",
                    x=0.5, y=0.5,
                    font_size=24,
                    showarrow=False,
                    font_color=self.color_palette['primary']
                )
            ]
        )
        
        return fig
    
    def create_trend_analysis(self, dfpmt):
        """Analyse des tendances"""
        if 'Date' not in dfpmt.columns:
            return None
        
        dfpmt['Date_dt'] = pd.to_datetime(dfpmt['Date'])
        daily_stats = dfpmt.groupby('Date_dt').agg(
            Transactions=('Transaction ID', 'count'),
            Amount=('Montant', 'sum'),
            Success_Count=('Statut', lambda x: (x == 'SUCCESS').sum()),
            Avg_Amount=('Montant', 'mean')
        ).reset_index()
        
        # Calculer les tendances
        daily_stats['Transactions_MA7'] = daily_stats['Transactions'].rolling(7, min_periods=1).mean()
        daily_stats['Amount_MA7'] = daily_stats['Amount'].rolling(7, min_periods=1).mean()
        
        fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=(
                '📈 Transactions (Moyenne Mobile 7j)',
                '💰 Montant (Moyenne Mobile 7j)',
                '✅ Transactions Succès',
                '📊 Montant Moyen par Transaction'
            ),
            vertical_spacing=0.15,
            horizontal_spacing=0.15
        )
        
        # Transactions avec moyenne mobile
        fig.add_trace(
            go.Scatter(
                x=daily_stats['Date_dt'],
                y=daily_stats['Transactions'],
                name="Transactions Journalières",
                mode='lines',
                line=dict(color=self.color_palette['primary'], width=1, dash='dot'),
                opacity=0.5
            ),
            row=1, col=1
        )
        
        fig.add_trace(
            go.Scatter(
                x=daily_stats['Date_dt'],
                y=daily_stats['Transactions_MA7'],
                name="Moyenne Mobile (7j)",
                mode='lines',
                line=dict(color=self.color_palette['primary'], width=3)
            ),
            row=1, col=1
        )
        
        # Montant avec moyenne mobile
        fig.add_trace(
            go.Scatter(
                x=daily_stats['Date_dt'],
                y=daily_stats['Amount'],
                name="Montant Journalier",
                mode='lines',
                line=dict(color=self.color_palette['success'], width=1, dash='dot'),
                opacity=0.5
            ),
            row=1, col=2
        )
        
        fig.add_trace(
            go.Scatter(
                x=daily_stats['Date_dt'],
                y=daily_stats['Amount_MA7'],
                name="Moyenne Mobile (7j)",
                mode='lines',
                line=dict(color=self.color_palette['success'], width=3)
            ),
            row=1, col=2
        )
        
        # Transactions succès
        fig.add_trace(
            go.Bar(
                x=daily_stats['Date_dt'],
                y=daily_stats['Success_Count'],
                name="Transactions Succès",
                marker_color=self.color_palette['success'],
                opacity=0.7
            ),
            row=2, col=1
        )
        
        # Montant moyen
        fig.add_trace(
            go.Scatter(
                x=daily_stats['Date_dt'],
                y=daily_stats['Avg_Amount'],
                name="Montant Moyen",
                mode='lines+markers',
                line=dict(color=self.color_palette['warning'], width=3),
                marker=dict(size=8)
            ),
            row=2, col=2
        )
        
        fig.update_layout(
            height=700,
            showlegend=True,
            template=self.theme,
            title_text="📈 Analyse des Tendances",
            hovermode="x unified",
            plot_bgcolor='white',
            paper_bgcolor='white'
        )
        
        # Configurer les axes
        for i in range(4):
            row = i // 2 + 1
            col = i % 2 + 1
            fig.update_xaxes(title_text="Date", row=row, col=col)
        
        fig.update_yaxes(title_text="Nombre", row=1, col=1)
        fig.update_yaxes(title_text="Montant (XOF)", row=1, col=2)
        fig.update_yaxes(title_text="Transactions", row=2, col=1)
        fig.update_yaxes(title_text="Montant (XOF)", row=2, col=2)
        
        return fig