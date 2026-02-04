import pandas as pd
import plotly.express as px
import streamlit as st
import csv
import numpy as np
from datetime import datetime
from utils.graph_enhancements import GraphEnhancer
from utils.download_report import ReportGenerator
from utils.helpers import metric_card, display_metrics_grid, create_summary_stats

# ==========================
# CONFIGURATION GLOBALE
# ==========================
DISPLAY_LIMIT = 5000


class waveciPayinProcessor:
    def __init__(self, data_file, partner_file):
        self.data_file = data_file
        self.partner_file = partner_file
        self.graph_enhancer = GraphEnhancer()
        self.report_generator = ReportGenerator()
        self.results_summary = {}
        # Cache pour éviter les recalculs inutiles
        self._cache = {}

    # =====================================================
    # CHARGEMENT ROBUSTE DES FICHIERS - OPTIMISÉ
    # =====================================================
    def load_file(self, file):
        """Charge un fichier CSV ou Excel avec gestion d'erreurs améliorée"""
        try:
            if file.name.endswith(".csv"):
                # Lecture optimisée - seulement ce qu'il faut pour détecter
                raw_data = file.read(50000).decode("utf-8", errors="ignore")  # 50KB max
                file.seek(0)
                
                # Détection rapide du délimiteur
                first_line = raw_data.split('\n')[0]
                delimiter = ','
                if ';' in first_line and first_line.count(';') > first_line.count(','):
                    delimiter = ';'
                elif '\t' in first_line:
                    delimiter = '\t'
                elif '|' in first_line:
                    delimiter = '|'
                
                # Essai rapide des encodings
                encodings = ['utf-8', 'latin-1', 'iso-8859-1', 'cp1252']
                for encoding in encodings:
                    try:
                        file.seek(0)
                        # Utiliser low_memory=False pour meilleure performance
                        df = pd.read_csv(file, delimiter=delimiter, encoding=encoding, 
                                        low_memory=False)
                        if not df.empty:
                            return df
                    except Exception:
                        continue
                
                # Fallback
                file.seek(0)
                return pd.read_csv(file, delimiter=delimiter, encoding='utf-8', 
                                 low_memory=False, error_bad_lines=False)

            elif file.name.endswith((".xlsx", ".xls")):
                try:
                    # Essayer d'abord avec openpyxl
                    return pd.read_excel(file, engine='openpyxl')
                except Exception:
                    # Fallback
                    file.seek(0)
                    return pd.read_excel(file)
            else:
                st.error("Format de fichier non supporté.")
                return None
        except Exception as e:
            st.error(f"Erreur lors du chargement du fichier : {str(e)}")
            return None

    # =====================================================
    # FONCTIONS UTILITAIRES OPTIMISÉES
    # =====================================================
    def _fast_extract_date(self, series):
        """Extrait la date de manière vectorisée et optimisée"""
        return series.astype(str).str[:10]

    def _calculate_statistics(self, dfpmt, df_filteredpmt):
        """Calcule les statistiques de manière optimisée"""
        # Calcul rapide des métriques de base
        total_transactions = len(dfpmt)
        matched = df_filteredpmt['OP'].sum() if 'OP' in df_filteredpmt.columns else 0
        
        # Utiliser value_counts pour les statuts
        if 'Statut' in dfpmt.columns:
            status_counts = dfpmt['Statut'].value_counts()
            success_count = status_counts.get('SUCCESS', 0)
        else:
            success_count = 0
            
        stats = {
            'total_transactions': total_transactions,
            'matched': matched,
            'unmatched': total_transactions - matched,
            'success_count': success_count,
            'success_rate': (success_count / total_transactions * 100) if total_transactions > 0 else 0,
            'reconciliation_rate': (matched / total_transactions * 100) if total_transactions > 0 else 0
        }
        
        # Ajouter les autres stats
        if 'Montant' in dfpmt.columns:
            stats['total_amount'] = dfpmt['Montant'].sum()
            stats['avg_amount'] = stats['total_amount'] / total_transactions if total_transactions > 0 else 0
            
        return stats

    # =====================================================
    # PIPELINE PRINCIPAL - STRUCTURE ORIGINALE MAIS OPTIMISÉE
    # =====================================================
    def process(self):
        """Pipeline principal optimisé sans changer la logique métier"""

        # Initialisation de la progression
        progress_bar = st.progress(0)
        status_text = st.empty()

        # ==========================
        # 1. CHARGEMENT OPTIMISÉ
        # ==========================
        status_text.text("📂 Chargement des fichiers...")
        pmt = self.load_file(self.data_file)
        dfop = self.load_file(self.partner_file)

        if pmt is None or dfop is None:
            st.error("Échec du chargement des fichiers.")
            return None

        progress_bar.progress(20)
        status_text.text("✅ Fichiers chargés")

        # ==========================
        # 2. PRETRAITEMENT PMT OPTIMISÉ
        # ==========================
        status_text.text("🔄 Prétraitement PMT...")
        
        # Utiliser la fonction vectorisée
        pmt['Date'] = self._fast_extract_date(pmt['created_at'])
        pmt["amount"] = pd.to_numeric(pmt["amount"], errors="coerce")
        
        # Supprimer les doublons (plus rapide avec keep='first')
        if 'transaction_id' in pmt.columns:
            pmt = pmt.drop_duplicates(subset='transaction_id', keep='first')

        # Renommage optimisé - garder uniquement les colonnes existantes
        rename_dict = {
            'created_at': 'Created Date',
            'payment_date': 'Payment Date',
            'operator': 'Operator',
            'external_transaction_id': 'External Transaction Id',
            'merchant_name': 'Merchant Name',
            'transaction_id': 'Transaction ID',
            'id_operator': 'ID Opérateur',
            'phone_number': 'Phone Number',
            'amount': 'Montant',
            'country': 'Pays',
            'fee_amount': 'Fee amount',
            'merchant_amount': 'Merchant amount',
            'statut': 'Statut'
        }
        
        existing_cols = {k: v for k, v in rename_dict.items() if k in pmt.columns}
        dfpmt = pmt.rename(columns=existing_cols)
        
        # Optimiser le type de Phone Number
        if 'Phone Number' in dfpmt.columns:
            dfpmt['Phone Number'] = dfpmt['Phone Number'].astype(str)

        progress_bar.progress(40)
        status_text.text("✅ PMT prétraité")

        # ==========================
        # 3. PRETRAITEMENT PARTENAIRE OPTIMISÉ
        # ==========================
        status_text.text("🔄 Prétraitement Partenaire...")
        
        # Extraction vectorisée
        dfop['DateCourte'] = self._fast_extract_date(dfop['Horodatage'])
        
        # Filtre optimisé
        if 'Type de transaction' in dfop.columns:
            ts = dfop[dfop['Type de transaction'] == 'api_checkout'].copy()
        else:
            ts = pd.DataFrame()

        progress_bar.progress(55)
        status_text.text("✅ Partenaire prétraité")

        # ==========================
        # 4. RÉCONCILIATION OPTIMISÉE (LOGIQUE IDENTIQUE)
        # ==========================
        status_text.text("🔍 Réconciliation...")
        
        # Préparer les données de mapping
        if 'Référence client' in dfop.columns:
            dfop_unique = dfop.drop_duplicates(subset='Référence client')
            
            # Créer les mappings une seule fois
            correspondance_date_op = dfop_unique.set_index('Référence client')['DateCourte'].astype(str)
            correspondance_idoperator = dfop_unique.set_index('Référence client')['Identifiant de session API']
            
            # Mappings optimisés
            dfpmt['DATEOP'] = dfpmt['Transaction ID'].map(correspondance_date_op)
            dfpmt['IDOPERATOR'] = dfpmt['Transaction ID'].map(correspondance_idoperator)

        # Réconciliation - garder la logique originale mais optimisée
        if 'Référence client' in ts.columns and 'Transaction ID' in dfpmt.columns:
            # Créer un set pour les recherches rapides (O(1) au lieu de O(n))
            ref_clients = set(ts['Référence client'].unique())
            dfpmt['OP'] = dfpmt['Transaction ID'].isin(ref_clients).astype(int)
            
            transaction_ids = set(dfpmt['Transaction ID'].unique())
            ts['PMT'] = ts['Référence client'].isin(transaction_ids).astype(int)

        # Calculs financiers - vectorisés quand possible
        if 'Montant' in dfpmt.columns:
            dfpmt['Nombre'] = dfpmt['Montant']
            dfpmt['Fraisop'] = dfpmt['Montant'] * 0.01
            
            if 'Fee amount' in dfpmt.columns:
                dfpmt['FraisPmt'] = dfpmt['Fee amount'] - dfpmt['Fraisop']
            
            # Éviter division par zéro
            mask = dfpmt['Montant'] != 0
            dfpmt['Tauxop'] = 0.0
            dfpmt.loc[mask, 'Tauxop'] = dfpmt.loc[mask, 'Fraisop'] / dfpmt.loc[mask, 'Montant']

        if 'Montant' in ts.columns and 'Frais' in ts.columns:
            ts['Nombre'] = ts['Montant']
            
            mask_ts = ts['Montant'] != 0
            ts['Tauxop'] = 0.0
            ts.loc[mask_ts, 'Tauxop'] = ts.loc[mask_ts, 'Frais'] / ts.loc[mask_ts, 'Montant']
            
            ts['Net'] = ts['Montant'] + ts['Frais']

        # Filtrer (logique identique)
        df_filteredpmt = dfpmt[dfpmt['OP'] == 1].copy()
        df_filtered = ts.copy()

        progress_bar.progress(75)
        status_text.text("✅ Réconciliation terminée")

        # ==========================
        # 5. CALCUL DES STATISTIQUES OPTIMISÉ
        # ==========================
        status_text.text("📊 Calcul des statistiques...")
        
        # Calculer les stats principales d'abord
        self.results_summary = self._calculate_statistics(dfpmt, df_filteredpmt)
        
        # Ajouter les stats supplémentaires si nécessaire
        additional_stats = create_summary_stats(dfpmt)
        self.results_summary.update(additional_stats)

        progress_bar.progress(100)
        status_text.text("✅ Traitement terminé")
        st.success("✅ Traitement terminé avec succès!")

        # ==========================
        # 6. AFFICHAGE OPTIMISÉ
        # ==========================
        # Pré-calculer les données pour éviter les recalculs dans les onglets
        preview_data = {
            'dfpmt': dfpmt,
            'dfop': dfop,
            'df_filteredpmt': df_filteredpmt,
            'ts': ts,
            'df_filtered': df_filtered,
            'results': self.results_summary
        }
        
        # Créer les onglets
        self._create_tabs(preview_data)
        
        return self.results_summary

    def _create_tabs(self, data):
        """Crée les onglets d'affichage optimisés"""
        tabs = st.tabs([
            "📊 Vue Globale",
            "👥 Rapport Réconciliation",
            "🔄 Analyse Détail",
            "📈 Analytics Avancés",
            "📥 Exports"
        ])

        # Onglet 1 - Vue Globale
        with tabs[0]:
            self._display_global_view(data)
        
        # Onglet 2 - Rapport Réconciliation
        with tabs[1]:
            self._display_reconciliation_view(data)
        
        # Onglet 3 - Analyse Détail
        with tabs[2]:
            self._display_detailed_analysis(data)
        
        # Onglet 4 - Analytics Avancés
        with tabs[3]:
            self._display_advanced_analytics(data)
        
        # Onglet 5 - Exports
        with tabs[4]:
            self._display_exports(data)

    def _display_global_view(self, data):
        """Affiche la vue globale optimisée"""
        st.subheader("📊 Dashboard Global")
        
        # Afficher les métriques
        display_metrics_grid(data['results'])
        
        st.markdown("---")
        st.subheader("📈 Visualisations Intéractives")
        
        # Graphique dashboard avec mise en cache
        cache_key = f"dashboard_{len(data['dfpmt'])}_{len(data['df_filteredpmt'])}"
        if cache_key not in self._cache:
            fig_dashboard = self.graph_enhancer.create_dashboard(data['dfpmt'], data['df_filteredpmt'])
            self._cache[cache_key] = fig_dashboard
        
        st.plotly_chart(self._cache[cache_key], use_container_width=True)

        # Graphiques secondaires
        col1, col2 = st.columns(2)
        
        with col1:
            fig_reconciliation = self.graph_enhancer.create_reconciliation_chart(
                data['results']['matched'],
                data['results']['unmatched'],
                data['results']['total_transactions']
            )
            st.plotly_chart(fig_reconciliation, use_container_width=True)
        
        with col2:
            # Vérifier si on a assez de données pour la heatmap
            if 'Date' in data['dfpmt'].columns and len(data['dfpmt']) > 10:
                heatmap_key = f"heatmap_{len(data['dfpmt'])}"
                if heatmap_key not in self._cache:
                    heatmap_fig = self.graph_enhancer.create_heatmap_calendar(data['dfpmt'])
                    if heatmap_fig:
                        self._cache[heatmap_key] = heatmap_fig
                
                if heatmap_key in self._cache:
                    st.plotly_chart(self._cache[heatmap_key], use_container_width=True)

    def _display_reconciliation_view(self, data):
        """Affiche le rapport de réconciliation optimisé"""
        st.subheader("👥 Rapport de Réconciliation WaveCI Payin")
        
        # Métriques principales
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric(
                "Total Transactions",
                data['results']['total_transactions'],
                delta=f"{data['results'].get('success_rate', 0):.1f}% taux succès"
            )
        
        with col2:
            st.metric(
                "Transactions Matchées",
                data['results']['matched'],
                delta=f"{data['results']['reconciliation_rate']:.1f}%"
            )
        
        with col3:
            if 'Statut' in data['df_filteredpmt'].columns:
                # Calcul optimisé avec masque booléen
                status_mask = data['df_filteredpmt']['Statut'].isin(['FAILED', 'PENDING'])
                maj_count = status_mask.sum()
                st.metric("Transactions à Mettre à Jour", maj_count)
            else:
                st.metric("Transactions à Mettre à Jour", 0)
        
        with col4:
            st.metric(
                "Transactions Non Matchées",
                data['results']['unmatched'],
                delta_color="inverse"
            )
        
        st.markdown("---")
        
        # Onglets de données
        tab_tcd1, tab_tcd2, tab_tcd3, tab_tcd4 = st.tabs([
            "📋 Données PMT",
            "🤝 Données Partenaire",
            "📊 TCD PMT",
            "📈 TCD Partenaire"
        ])
        
        # Limiter l'affichage pour la performance
        dfpmt_view = data['dfpmt'].head(DISPLAY_LIMIT)
        dfop_view = data['dfop'].head(DISPLAY_LIMIT)
        
        with tab_tcd1:
            st.caption(f"Aperçu des {len(dfpmt_view):,} premières lignes sur {len(data['dfpmt']):,}")
            st.dataframe(dfpmt_view, use_container_width=True, height=400)
        
        with tab_tcd2:
            st.caption(f"Aperçu des {len(dfop_view):,} premières lignes sur {len(data['dfop']):,}")
            st.dataframe(dfop_view, use_container_width=True, height=400)
        
        with tab_tcd3:
            if not data['df_filteredpmt'].empty and 'DATEOP' in data['df_filteredpmt'].columns:
                # Pivot table simplifiée
                tcdpmt = pd.pivot_table(
                    data['df_filteredpmt'],
                    values='Montant',
                    index=['DATEOP', 'Statut'],
                    aggfunc=['count', 'sum'],
                    fill_value=0
                )
                st.dataframe(tcdpmt, use_container_width=True, height=400)
        
        with tab_tcd4:
            if not data['df_filtered'].empty and 'DateCourte' in data['df_filtered'].columns:
                tcdpartner = pd.pivot_table(
                    data['df_filtered'],
                    values='Net',
                    index=['DateCourte'],
                    aggfunc=['count', 'sum'],
                    fill_value=0
                )
                st.dataframe(tcdpartner, use_container_width=True, height=400)

    def _display_detailed_analysis(self, data):
        """Affiche l'analyse détaillée optimisée"""
        st.subheader("🔍 Analyse Détaillée")
        
        # Calculs optimisés des transactions problématiques
        dfpmt = data['dfpmt']
        ts = data['ts']
        
        # Utiliser des masques booléens pour plus de vitesse
        if 'OP' in dfpmt.columns and 'Statut' in dfpmt.columns:
            op_mask = dfpmt['OP'] == 1
            success_mask = dfpmt['Statut'] == 'SUCCESS'
            pending_mask = dfpmt['Statut'] == 'PENDING'
            
            maj_failed_a_succes = dfpmt[~success_mask & op_mask]
            trx_succes_abs = dfpmt[success_mask & ~op_mask]
            trx_en_attente_abs = dfpmt[pending_mask & ~op_mask]
        else:
            maj_failed_a_succes = pd.DataFrame()
            trx_succes_abs = pd.DataFrame()
            trx_en_attente_abs = pd.DataFrame()
        
        if 'PMT' in ts.columns:
            trx_succes_partner_abs_pmt = ts[ts['PMT'] == 0]
        else:
            trx_succes_partner_abs_pmt = pd.DataFrame()

        # Afficher dans des expanders
        problematic_sections = [
            ("🔴 Transactions à mettre à jour en SUCCESS", maj_failed_a_succes, True),
            ("🔵 Transactions en attente PMT absentes chez partenaire", trx_en_attente_abs, False),
            ("🟠 Transactions SUCCES partenaire absentes PMT", trx_succes_partner_abs_pmt, False),
            ("🟢 Transactions SUCCES absentes chez partenaire", trx_succes_abs, False)
        ]
        
        for title, df_section, expanded in problematic_sections:
            with st.expander(title, expanded=expanded):
                if not df_section.empty:
                    display_df = df_section.head(DISPLAY_LIMIT)
                    st.dataframe(display_df, use_container_width=True, height=300)
                    st.caption(f"{len(df_section):,} transactions")
                else:
                    st.success("✅ Aucune transaction de ce type")
        
        # Analyse par segment
        st.subheader("📊 Analyse par Segment")
        
        col1, col2 = st.columns(2)
        
        with col1:
            if all(col in data['df_filteredpmt'].columns for col in ['Merchant Name', 'Pays', 'Operator']):
                # Limiter les résultats pour la performance
                select_marchand = data['df_filteredpmt'].groupby(
                    ['Pays', 'Merchant Name', 'Operator']
                ).agg(
                    Nombre=('Montant', 'count'),
                    Volume_transaction=('Montant', 'sum')
                ).sort_values('Volume_transaction', ascending=False).head(50)
                
                st.write("**Top 50 Marchands par Volume:**")
                st.dataframe(select_marchand, use_container_width=True, height=400)
        
        with col2:
            if 'Pays' in data['df_filteredpmt'].columns:
                select_country = data['df_filteredpmt'].groupby(['Pays']).agg(
                    Nombre=('Montant', 'count'),
                    Volume=('Montant', 'sum')
                ).sort_values('Volume', ascending=False)
                
                st.write("**Transactions par Pays:**")
                st.dataframe(select_country, use_container_width=True, height=400)

    def _display_advanced_analytics(self, data):
        """Affiche les analytics avancés optimisés"""
        st.subheader("📈 Analytics Avancés")
        
        # Graphique de tendance avec cache
        trend_key = f"trend_{len(data['dfpmt'])}"
        if trend_key not in self._cache:
            fig_trend = self.graph_enhancer.create_trend_analysis(data['dfpmt'])
            if fig_trend:
                self._cache[trend_key] = fig_trend
        
        if trend_key in self._cache:
            st.plotly_chart(self._cache[trend_key], use_container_width=True)
        
        # Analyse temporelle
        st.subheader("⏰ Analyse Temporelle Détaillée")
        
        col1, col2 = st.columns(2)
        
        with col1:
            if 'Date' in data['dfpmt'].columns:
                # Créer une copie temporaire pour éviter de modifier l'original
                df_temp = data['dfpmt'].copy()
                df_temp['Date_dt'] = pd.to_datetime(df_temp['Date'], errors='coerce')
                df_temp['Jour'] = df_temp['Date_dt'].dt.day_name(locale='fr')
                
                day_order = ['Lundi', 'Mardi', 'Mercredi', 'Jeudi', 'Vendredi', 'Samedi', 'Dimanche']
                
                # Aggrégation optimisée
                by_day = df_temp.groupby('Jour').agg({
                    'Montant': 'sum',
                    'Transaction ID': 'count'
                }).reindex(day_order).fillna(0)
                
                # Créer le graphique seulement si on a des données
                if not by_day.empty and by_day['Montant'].sum() > 0:
                    fig_day = px.bar(
                        by_day,
                        x=by_day.index,
                        y='Montant',
                        title="📅 Volume par Jour de la Semaine",
                        labels={'x': 'Jour', 'y': 'Montant (XOF)'},
                        color='Montant',
                        color_continuous_scale='Viridis'
                    )
                    st.plotly_chart(fig_day, use_container_width=True)
        
        with col2:
            if 'Created Date' in data['dfpmt'].columns:
                df_temp = data['dfpmt'].copy()
                df_temp['Heure'] = pd.to_datetime(df_temp['Created Date'], errors='coerce').dt.hour
                
                by_hour = df_temp.groupby('Heure').agg({
                    'Montant': 'sum',
                    'Transaction ID': 'count'
                }).reset_index()
                
                if not by_hour.empty and by_hour['Montant'].sum() > 0:
                    fig_hour = px.area(
                        by_hour,
                        x='Heure',
                        y='Montant',
                        title="⏰ Volume par Heure de la Journée",
                        labels={'x': 'Heure', 'y': 'Montant (XOF)'},
                        markers=True,
                        line_shape='spline'
                    )
                    st.plotly_chart(fig_hour, use_container_width=True)
        
        # Métriques de performance
        st.subheader("📊 Performance Metrics")
        
        if 'Montant' in data['dfpmt'].columns and 'Statut' in data['dfpmt'].columns:
            # Calculs optimisés
            dfpmt = data['dfpmt']
            total_count = len(dfpmt)
            
            if 'Statut' in dfpmt.columns:
                success_mask = dfpmt['Statut'] == 'SUCCESS'
                success_count = success_mask.sum()
                success_amount = dfpmt.loc[success_mask, 'Montant'].sum()
            else:
                success_count = 0
                success_amount = 0
                
            total_amount = dfpmt['Montant'].sum()
            
            performance_metrics = {
                'Conversion Rate': f"{(success_count / total_count * 100):.2f}%",
                'Avg Transaction Value': f"{dfpmt['Montant'].mean():,.0f} XOF",
                'Transaction Value Std Dev': f"{dfpmt['Montant'].std():,.0f} XOF",
                'Success Value Concentration': f"{(success_amount / total_amount * 100):.2f}%" if total_amount > 0 else "0%"
            }
            
            # Afficher sous forme de colonnes
            cols = st.columns(3)
            metrics_items = list(performance_metrics.items())
            
            for i, (metric, value) in enumerate(metrics_items):
                with cols[i % 3]:
                    st.metric(metric, value)

    def _display_exports(self, data):
        """Affiche les options d'export optimisées"""
        st.subheader("📥 Exports et Rapports")
        
        col1, col2 = st.columns([3, 2])
        
        with col1:
            st.markdown("### 📊 Génération de Rapports")
            st.info("""
            Générez des rapports détaillés au format Excel contenant :
            - Résumé exécutif
            - KPIs détaillés
            - Données complètes (limitées à 10,000 lignes)
            - Analyses par segment
            - Transactions problématiques
            - Statistiques quotidiennes
            """)
        
        with col2:
            st.markdown("### ⚙️ Options d'Export")
            
            # Options simplifiées pour l'export
            limit_data = st.checkbox("Limiter à 10,000 lignes par export", value=True)
            export_format = st.radio(
                "Format principal",
                ["Excel Complet", "CSV Simple"],
                index=0
            )
        
        st.markdown("---")
        
        # Boutons d'export
        col_dl1, col_dl2, col_dl3 = st.columns(3)
        
        with col_dl1:
            if st.button("📥 Générer Rapport Complet", type="primary", use_container_width=True):
                with st.spinner("🔄 Génération du rapport en cours..."):
                    try:
                        # Préparer les données exportées
                        export_limit = 10000 if limit_data else None
                        
                        dfpmt_export = data['dfpmt'].head(export_limit) if export_limit else data['dfpmt']
                        dfop_export = data['dfop'].head(export_limit) if export_limit else data['dfop']
                        df_filteredpmt_export = data['df_filteredpmt'].head(export_limit) if export_limit else data['df_filteredpmt']
                        
                        report = self.report_generator.create_excel_report(
                            dfpmt_export, dfop_export, df_filteredpmt_export, 
                            data['ts'], "WaveCI Payin"
                        )
                        
                        st.download_button(
                            label="⬇️ Télécharger Excel",
                            data=report,
                            file_name=f"rapport_reconciliation_wave_payin_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                            type="primary",
                            use_container_width=True
                        )
                    except Exception as e:
                        st.error(f"Erreur lors de la génération du rapport : {str(e)}")
        
        with col_dl2:
            if st.button("📄 Exporter Données Matchées", use_container_width=True):
                # Préparer l'export
                export_limit = 10000 if limit_data else None
                df_export = data['df_filteredpmt'].head(export_limit) if export_limit else data['df_filteredpmt']
                
                csv_data = df_export.to_csv(index=False).encode('utf-8')
                st.download_button(
                    label="⬇️ Télécharger CSV",
                    data=csv_data,
                    file_name=f"transactions_matchées_{datetime.now().strftime('%Y%m%d')}.csv",
                    mime="text/csv",
                    use_container_width=True
                )
        
        with col_dl3:
            if st.button("📋 Exporter Transactions à mettre à jour", use_container_width=True):
                # Trouver les transactions problématiques
                if 'OP' in data['dfpmt'].columns and 'Statut' in data['dfpmt'].columns:
                    op_mask = data['dfpmt']['OP'] == 1
                    success_mask = data['dfpmt']['Statut'] == 'SUCCESS'
                    problematic = data['dfpmt'][~success_mask & op_mask]
                    
                    if not problematic.empty:
                        export_limit = 10000 if limit_data else None
                        df_export = problematic.head(export_limit) if export_limit else problematic
                        
                        csv_data = df_export.to_csv(index=False).encode('utf-8')
                        st.download_button(
                            label="⬇️ Télécharger CSV",
                            data=csv_data,
                            file_name=f"transactions_problématiques_{datetime.now().strftime('%Y%m%d')}.csv",
                            mime="text/csv",
                            use_container_width=True
                        )
                    else:
                        st.info("✅ Aucune transaction problématique à exporter")
        
        # Aperçu des données
        st.subheader("👁️ Aperçu des Données")
        
        preview_tab1, preview_tab2 = st.tabs(["Données PMT", "Données Partenaire"])
        
        with preview_tab1:
            display_limit = min(DISPLAY_LIMIT, len(data['dfpmt']))
            st.caption(f"Aperçu des {display_limit:,} premières lignes sur {len(data['dfpmt']):,}")
            st.dataframe(data['dfpmt'].head(display_limit), use_container_width=True, height=400)
        
        with preview_tab2:
            display_limit = min(DISPLAY_LIMIT, len(data['dfop']))
            st.caption(f"Aperçu des {display_limit:,} premières lignes sur {len(data['dfop']):,}")
            st.dataframe(data['dfop'].head(display_limit), use_container_width=True, height=400)