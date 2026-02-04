import pandas as pd
import plotly.express as px
import streamlit as st
import csv
import numpy as np
from datetime import datetime
from utils.graph_enhancements import GraphEnhancer
from utils.download_report import ReportGenerator
from utils.helpers import metric_card, display_metrics_grid, create_summary_stats

class ifuturPayoutProcessor:
    def __init__(self, data_file, partner_file):
        self.data_file = data_file
        self.partner_file = partner_file
        self.graph_enhancer = GraphEnhancer()
        self.report_generator = ReportGenerator()
        self.results_summary = {}
    
    def load_file(self, file):
        """Charge un fichier CSV ou Excel avec gestion d'erreurs améliorée"""
        try:
            if file.name.endswith(".csv"):
                raw_data = file.read().decode("utf-8", errors="ignore")
                dialect = csv.Sniffer().sniff(raw_data.split("\n")[0])
                delimiter = dialect.delimiter
                file.seek(0)
                
                # Essayer plusieurs encodages
                encodings = ['utf-8', 'latin-1', 'iso-8859-1', 'cp1252']
                for encoding in encodings:
                    try:
                        file.seek(0)
                        df = pd.read_csv(file, delimiter=delimiter, encoding=encoding)
                        if not df.empty:
                            return df
                    except:
                        continue
                
                # Si aucun encodage ne fonctionne, utiliser utf-8 avec errors='ignore'
                file.seek(0)
                return pd.read_csv(file, delimiter=delimiter, encoding='utf-8', errors='ignore')
                
            elif file.name.endswith((".xlsx", ".xls")):
                # Essayer de lire toutes les feuilles
                try:
                    return pd.read_excel(file)
                except:
                    # Essayer avec openpyxl engine
                    return pd.read_excel(file, engine='openpyxl')
            else:
                st.error("Format de fichier non supporté.")
                return None
        except Exception as e:
            st.error(f"Erreur lors du chargement du fichier : {str(e)}")
            return None
    
    def process(self):
        """Traite les données et affiche les résultats"""
        
        # Barre de progression
        progress_bar = st.progress(0)
        
        # Étape 1: Chargement des données
        with st.spinner("📂 Chargement des fichiers..."):
            pmt = self.load_file(self.data_file)
            dfop = self.load_file(self.partner_file)
            
            if pmt is None or dfop is None:
                st.error("Échec du chargement des fichiers. Veuillez vérifier les formats.")
                return
            
            progress_bar.progress(25)
        
        # Étape 2: Prétraitement PMT
        with st.spinner("🔄 Prétraitement des données PMT..."):
            # Nettoyage PMT
            def extractday(dated):
                parts = dated.split(' ')
                return parts[0]
            
            pmt['Date'] = pmt['created_at'].apply(extractday)
            pmt["amount"] = pd.to_numeric(pmt["amount"], errors="coerce")
            pmt = pmt.drop_duplicates(subset='transaction_id', keep='first')
            
            dfpmt = pmt.rename(columns={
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
            })
            
            dfpmt['Phone Number'] = dfpmt['Phone Number'].astype(str)
            progress_bar.progress(40)
        
        # Étape 3: Prétraitement partenaire
        with st.spinner("🔄 Prétraitement des données partenaire..."):
            # Nettoyage Ifutur
            def extractdays(dateds):
                parts = dateds.split('à')
                return parts[0]
            dfop['Date'] = dfop['DATE'].apply(extractdays)
            dfop = dfop.rename(columns={'RÉFÉRENCE': 'REFERENCE',})
            dfop["MONTANT"] = pd.to_numeric(dfop["MONTANT"], errors="coerce")
            dfop["FRAIS DE TRANSCTION"] = pd.to_numeric(dfop["FRAIS DE TRANSCTION"], errors="coerce")
            dfop['Taux(%)']=(dfop["FRAIS DE TRANSCTION"] / dfop["MONTANT"])*100
            dfop['STATUT']=dfop['STATUT'].replace(['Envoyé'], ['success'])
            ts= dfop.loc[(dfop['STATUT'] == "success")]

            progress_bar.progress(55)
        
        # Étape 4: Réconciliation
        with st.spinner("🔍 Réconciliation des transactions..."):
            # Mise en place de recherche pour récupération chez le partenaire
            dfop_unique = dfop.drop_duplicates(subset='REFERENCE')
            
            # Vérification des correspondances
            correspondance_statut_op = dfop_unique.set_index('REFERENCE')['STATUT']
            correspondance_date_op = dfop_unique.set_index('REFERENCE')['Date'].astype(object)
            correspondance_idoperator = dfop_unique.set_index('REFERENCE')['CANAL']
            #correspondance_operator = dfop_unique.set_index('REFERENCE')['payment_method']
            
            # Ajout des colonnes correspondantes à dfpmt
            dfpmt['DATEOP'] = dfpmt['ID Opérateur'].map(correspondance_date_op)
            dfpmt['STATUTOP'] = dfpmt['ID Opérateur'].map(correspondance_statut_op)
            dfpmt['IDOPERATOR'] = dfpmt['ID Opérateur'].map(correspondance_idoperator)
            #dfpmt['OPERATOR'] = dfpmt['Transaction ID'].map(correspondance_operator)
            
            # Marquage des correspondances
            dfpmt['OP'] = dfpmt['ID Opérateur'].isin(ts['REFERENCE']).astype(int)
            ts['PMT'] = ts['REFERENCE'].isin(dfpmt['ID Opérateur']).astype(int)
            
            dfpmt['Nombre'] = dfpmt['Montant']
            ts['Nombre'] = ts['MONTANT']
            
            df_filteredpmt = dfpmt[dfpmt['OP'] == 1]
            progress_bar.progress(75)
        
        # Étape 5: Calcul des statistiques
        with st.spinner("📊 Calcul des statistiques..."):
            # Statistiques de base
            self.results_summary = create_summary_stats(dfpmt)
            self.results_summary['matched'] = df_filteredpmt['OP'].sum()
            self.results_summary['unmatched'] = len(dfpmt) - self.results_summary['matched']
            self.results_summary['reconciliation_rate'] = (self.results_summary['matched'] / len(dfpmt)) * 100
            
            progress_bar.progress(100)
        
        # Étape 6: Affichage des résultats
        st.success("✅ Traitement terminé avec succès!")
        
        # Création des onglets
        tabs = st.tabs([
            "📊 Vue Globale", 
            "👥 Rapport Reconciliation", 
            "🔄 Analyse Détail", 
            "📈 Analytics Avancés",
            "📥 Exports"
        ])
        
        # ==================================
        # Onglet 1 : Vue Globale
        # ==================================
        with tabs[0]:
            st.subheader("📊 Dashboard Global")
            
            # Affichage des métriques
            display_metrics_grid(self.results_summary)
            
            st.markdown("---")
            
            # Dashboard graphique
            st.subheader("📈 Visualisations Intéractives")
            
            # Créer le dashboard principal
            fig_dashboard = self.graph_enhancer.create_dashboard(dfpmt, df_filteredpmt)
            st.plotly_chart(fig_dashboard, use_container_width=True)
            
            # Graphique de réconciliation
            col1, col2 = st.columns(2)
            with col1:
                fig_reconciliation = self.graph_enhancer.create_reconciliation_chart(
                    self.results_summary['matched'],
                    self.results_summary['unmatched'],
                    len(dfpmt)
                )
                st.plotly_chart(fig_reconciliation, use_container_width=True)
            
            with col2:
                # Heatmap calendrier
                heatmap_fig = self.graph_enhancer.create_heatmap_calendar(dfpmt)
                if heatmap_fig:
                    st.plotly_chart(heatmap_fig, use_container_width=True)
        
        # ==================================
        # Onglet 2 : Rapport Reconciliation
        # ==================================
        with tabs[1]:
            st.subheader("👥 Rapport de Réconciliation Ifutur Payout")
            
            # Métriques de réconciliation
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric(
                    "Total Transactions",
                    len(dfpmt),
                    delta=f"{self.results_summary.get('success_rate', 0):.1f}% taux succès"
                )
            with col2:
                st.metric(
                    "Transactions Matchées",
                    self.results_summary['matched'],
                    delta=f"{self.results_summary['reconciliation_rate']:.1f}%"
                )
            with col3:
                maj = df_filteredpmt[ 
                    (df_filteredpmt['Statut'] == 'PENDING')
                ]
                st.metric(
                    "Transactions à Mettre à Jour",
                    len(maj)
                )
            with col4:
                st.metric(
                    "Transactions Non Matchées",
                    self.results_summary['unmatched'],
                    delta_color="inverse"
                )
            
            st.markdown("---")
            
            # Tableaux croisés dynamiques
            tab_tcd1, tab_tcd2, tab_tcd3, tab_tcd4 = st.tabs([
                "📋 Données PMT", 
                "🤝 Données Partenaire", 
                "📊 TCD PMT", 
                "📈 TCD Partenaire"
            ])
            
            with tab_tcd1:
                st.dataframe(dfpmt, use_container_width=True)
                
            with tab_tcd2:
                st.dataframe(dfop, use_container_width=True)
                
            with tab_tcd3:
                tcdpmt = pd.pivot_table(
                    df_filteredpmt,
                    values=['Montant', 'Nombre'],
                    index=['DATEOP', 'Statut'],
                    aggfunc={'Nombre': 'count', 'Montant': 'sum'},
                    fill_value=0,
                    margins=True,
                    margins_name='Total'
                )
                st.dataframe(tcdpmt, use_container_width=True)
                
            with tab_tcd4:
                tcdpartner = pd.pivot_table(
                    ts,
                    values=['Nombre', 'MONTANT'],
                    index=['Date', 'STATUT'],
                    aggfunc={'Nombre': 'count', 'MONTANT': 'sum'},
                    fill_value=0,
                    margins=True,
                    margins_name='Total'
                )
                st.dataframe(tcdpartner, use_container_width=True)
        
        # ==================================
        # Onglet 3 : Analyse Détail
        # ==================================
        with tabs[2]:
            st.subheader("🔍 Analyse Détaillée")
            
            # Transactions problématiques
            maj_failed_a_succes = dfpmt.loc[
                (dfpmt['Statut'] == 'FAILED') & (dfpmt['OP'] == 1)
            ]
            maj_pending_a_succes = dfpmt.loc[
                (dfpmt['Statut'] == 'PENDING') & (dfpmt['OP'] == 1)
            ]
            trx_succes_abs = dfpmt.loc[
                (dfpmt['Statut'] == 'SUCCESS') & (dfpmt['OP'] == 0)
            ]
            trx_en_attente_abs = dfpmt.loc[
                (dfpmt['Statut'] == 'PENDING') & (dfpmt['OP'] == 0)
            ]
            trx_succes_cinetpay_abs_pmt = ts.loc[
                (ts['STATUT'] == 'success') & (ts['PMT'] == 0)
            ]
            
            # Affichage des sections
            with st.expander("🔴 Pertes", expanded=True):
                if not maj_failed_a_succes.empty:
                    st.dataframe(maj_failed_a_succes, use_container_width=True)
                    st.caption(f"Total: {len(maj_failed_a_succes)} transactions")
                else:
                    st.success("✅ Aucune Pertes trouvées")
            
            with st.expander("🟡 Transactions PENDING à mettre à jour en SUCCESS"):
                if not maj_pending_a_succes.empty:
                    st.dataframe(maj_pending_a_succes, use_container_width=True)
                    st.caption(f"Total: {len(maj_pending_a_succes)} transactions")
                else:
                    st.success("✅ Aucune transaction PENDING à mettre à jour")
            
            with st.expander("🔵 Transactions en attente PMT absentes chez partenaire"):
                if not trx_en_attente_abs.empty:
                    st.dataframe(trx_en_attente_abs, use_container_width=True)
                    st.caption(f"Total: {len(trx_en_attente_abs)} transactions")
                else:
                    st.success("✅ Aucune transaction en attente absente")
            
            with st.expander("🟠 Transactions SUCCES partenaire absentes PMT"):
                if not trx_succes_cinetpay_abs_pmt.empty:
                    st.dataframe(trx_succes_cinetpay_abs_pmt, use_container_width=True)
                    st.caption(f"Total: {len(trx_succes_cinetpay_abs_pmt)} transactions")
                else:
                    st.success("✅ Aucune transaction partenaire absente")
            
            with st.expander("🟢 Transactions SUCCES absentes chez partenaire"):
                if not trx_succes_abs.empty:
                    st.dataframe(trx_succes_abs, use_container_width=True)
                    st.caption(f"Total: {len(trx_succes_abs)} transactions")
                else:
                    st.success("✅ Aucune transaction SUCCESS absente")
            
            # Analyse par marchand et opérateur
            st.subheader("📊 Analyse par Segment")
            
            col1, col2 = st.columns(2)
            
            with col1:
                if 'Merchant Name' in dfpmt.columns:
                    select_marchand = df_filteredpmt.groupby([
                        'Merchant Name'
                    ]).agg(
                        Nombre=('Montant', 'count'),
                        Volume_transaction=('Montant', 'sum')
                    ).sort_values('Volume_transaction', ascending=False)
                    
                    st.write("**Transactions par Marchand:**")
                    st.dataframe(select_marchand, use_container_width=True)
            
            with col2:
                select_country = df_filteredpmt.groupby(['Pays']).agg(
                    Nombre=('Montant', 'count'),
                    Volume=('Montant', 'sum')
                ).sort_values('Volume', ascending=False)
                
                st.write("**Transactions par Pays:**")
                st.dataframe(select_country, use_container_width=True)
        
        # ==================================
        # Onglet 4 : Analytics Avancés
        # ==================================
        with tabs[3]:
            st.subheader("📈 Analytics Avancés")
            
            # Analyse temporelle avancée
            fig_trend = self.graph_enhancer.create_trend_analysis(dfpmt)
            if fig_trend:
                st.plotly_chart(fig_trend, use_container_width=True)
            
            # Distribution temporelle détaillée
            st.subheader("⏰ Analyse Temporelle Détaillée")
            
            col1, col2 = st.columns(2)
            
            with col1:
                # Analyse par jour de la semaine
                if 'Date' in dfpmt.columns:
                    dfpmt['Date_dt'] = pd.to_datetime(dfpmt['Date'])
                    dfpmt['Jour'] = dfpmt['Date_dt'].dt.day_name(locale='fr')
                    
                    day_order = ['Lundi', 'Mardi', 'Mercredi', 'Jeudi', 'Vendredi', 'Samedi', 'Dimanche']
                    by_day = dfpmt.groupby('Jour').agg({
                        'Montant': 'sum', 
                        'Transaction ID': 'count'
                    }).reindex(day_order)
                    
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
                # Analyse par heure
                if 'Created Date' in dfpmt.columns:
                    dfpmt['Heure'] = pd.to_datetime(dfpmt['Created Date']).dt.hour
                    by_hour = dfpmt.groupby('Heure').agg({
                        'Montant': 'sum', 
                        'Transaction ID': 'count'
                    }).reset_index()
                    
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
            
            # Analyse des performances
            st.subheader("📊 Performance Metrics")
            
            # Calculer des métriques avancées
            if 'Montant' in dfpmt.columns and 'Statut' in dfpmt.columns:
                performance_metrics = {
                    'Conversion Rate': f"{(dfpmt[dfpmt['Statut'] == 'SUCCESS'].shape[0] / len(dfpmt) * 100):.2f}%",
                    'Avg Transaction Value': f"{dfpmt['Montant'].mean():,.0f} XOF",
                    'Transaction Value Std Dev': f"{dfpmt['Montant'].std():,.0f} XOF",
                    'Peak Hour': dfpmt['Heure'].mode()[0] if 'Heure' in dfpmt.columns else 'N/A',
                    'Most Active Day': dfpmt['Jour'].mode()[0] if 'Jour' in dfpmt.columns else 'N/A',
                    'Success Value Concentration': f"{(dfpmt[dfpmt['Statut'] == 'SUCCESS']['Montant'].sum() / dfpmt['Montant'].sum() * 100):.2f}%"
                }
                
                perf_df = pd.DataFrame(list(performance_metrics.items()), columns=['Metric', 'Value'])
                st.dataframe(perf_df, use_container_width=True, hide_index=True)
        
        # ==================================
        # Onglet 5 : Exports
        # ==================================
        with tabs[4]:
            st.subheader("📥 Exports et Rapports")
            
            col1, col2 = st.columns([3, 2])
            
            with col1:
                st.markdown("### 📊 Génération de Rapports")
                st.info("""
                Générez des rapports détaillés au format Excel contenant :
                - Résumé exécutif
                - KPIs détaillés
                - Données complètes
                - Analyses par segment
                - Transactions problématiques
                - Statistiques quotidiennes
                """)
            
            with col2:
                st.markdown("### ⚙️ Options d'Export")
                
                report_type = st.selectbox(
                    "Type de rapport",
                    ["Complet (Excel)", "Résumé (CSV)", "Transactions Problématiques"]
                )
                
                include_charts = st.checkbox("Inclure les graphiques (PDF)", value=True)
                compress_report = st.checkbox("Compresser le rapport (ZIP)", value=True)
            
            st.markdown("---")
            
            # Boutons de téléchargement
            col_dl1, col_dl2, col_dl3 = st.columns(3)
            
            with col_dl1:
                if st.button("📥 Générer Rapport Complet", type="primary", use_container_width=True):
                    with st.spinner("🔄 Génération du rapport en cours..."):
                        try:
                            report = self.report_generator.create_excel_report(
                                dfpmt, dfop, df_filteredpmt, ts, "Ifutur Payin"
                            )
                            
                            st.download_button(
                                label="⬇️ Télécharger Excel",
                                data=report,
                                file_name=f"rapport_reconciliation_ifutur_payout_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                                type="primary",
                                use_container_width=True
                            )
                        except Exception as e:
                            st.error(f"Erreur lors de la génération du rapport : {str(e)}")
            
            with col_dl2:
                if st.button("📄 Exporter Données Matchées", use_container_width=True):
                    csv = df_filteredpmt.to_csv(index=False).encode('utf-8')
                    st.download_button(
                        label="⬇️ Télécharger CSV",
                        data=csv,
                        file_name=f"transactions_matchées_{datetime.now().strftime('%Y%m%d')}.csv",
                        mime="text/csv",
                        use_container_width=True
                    )
            
            with col_dl3:
                if st.button("📋 Exporter Transactions Problématiques", use_container_width=True):
                    problematic = pd.concat([
                        maj_failed_a_succes,
                        maj_pending_a_succes,
                        trx_succes_abs
                    ])
                    
                    if not problematic.empty:
                        csv = problematic.to_csv(index=False).encode('utf-8')
                        st.download_button(
                            label="⬇️ Télécharger CSV",
                            data=csv,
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
                st.dataframe(dfpmt.head(100), use_container_width=True)
                st.caption(f"Aperçu des premières 100 lignes sur {len(dfpmt)} totales")
            
            with preview_tab2:
                st.dataframe(dfop.head(100), use_container_width=True)
                st.caption(f"Aperçu des premières 100 lignes sur {len(dfop)} totales")
        
        return self.results_summary