import pandas as pd
import io
from datetime import datetime
import numpy as np
from typing import Dict, Optional, Tuple


DISPLAY_LIMIT = 5000
EXCEL_MAX_ROWS = 5000


class ReportGenerator:
    """Générateur de rapports Excel optimisé pour la performance"""

    def __init__(self):
        self.date_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        self._cache = {}  # Cache pour les calculs récurrents

    # ------------------------------------------------------------------
    # ------------------------- CORE EXPORT -----------------------------
    # ------------------------------------------------------------------

    def create_excel_report(self, dfpmt: pd.DataFrame, dfop: pd.DataFrame, 
                          df_filteredpmt: pd.DataFrame, ts: str, 
                          processor_name: str) -> io.BytesIO:
        """Crée un rapport Excel optimisé"""
        output = io.BytesIO()
        
        # Utiliser des copies limitées pour l'export
        dfpmt_export = dfpmt.head(DISPLAY_LIMIT).copy()
        dfop_export = dfop.head(DISPLAY_LIMIT).copy()
        
        # Pré-calculer les agrégations fréquentes
        self._precompute_aggregations(dfpmt, df_filteredpmt)
        
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            # Écrire les feuilles les plus importantes d'abord
            self._write_safe(writer, 'Données PMT', dfpmt_export)
            self._write_safe(writer, 'Données Partenaire', dfop_export)
            
            if not df_filteredpmt.empty:
                self._write_safe(writer, 'Transactions Matchées', df_filteredpmt)
            
            # Écrire les résumés (utilisant le cache)
            self._write_executive_summary(writer, dfpmt, df_filteredpmt)
            self._write_detailed_kpis(writer, dfpmt, df_filteredpmt, ts)
            
            # Écrire les analyses groupées (plus rapides avec groupby optimisé)
            self._write_grouped_analyses(writer, dfpmt)
            
            # Écrire les transactions problématiques
            self._write_problematic_transactions(writer, dfpmt, df_filteredpmt)
            
            # Écrire les logs et métadonnées
            self._write_logs_and_metadata(writer, dfpmt, df_filteredpmt, ts, processor_name)
        
        output.seek(0)
        return output

    # ------------------------------------------------------------------
    # ----------------------- OPTIMIZED WRITERS -------------------------
    # ------------------------------------------------------------------

    def _write_safe(self, writer, sheet_name: str, df: pd.DataFrame, index: bool = False):
        """Écrit un DataFrame dans Excel de manière optimisée"""
        if df is None or df.empty:
            return
            
        # Limiter le nom de la feuille
        sheet_name = sheet_name[:31]
        
        # Optimisation : écrire directement sans conversion intermédiaire
        if len(df) <= EXCEL_MAX_ROWS:
            # Désactiver l'écriture des index et des noms de colonnes si non nécessaires
            df.to_excel(writer, sheet_name=sheet_name, index=index, header=not df.empty)
        else:
            # Diviser en chunks de manière optimale
            n_chunks = (len(df) + EXCEL_MAX_ROWS - 1) // EXCEL_MAX_ROWS
            for i in range(n_chunks):
                start_idx = i * EXCEL_MAX_ROWS
                end_idx = min((i + 1) * EXCEL_MAX_ROWS, len(df))
                chunk = df.iloc[start_idx:end_idx]
                chunk_name = f"{sheet_name}_{i+1}"
                chunk.to_excel(writer, sheet_name=chunk_name, index=index)

    def _write_executive_summary(self, writer, dfpmt: pd.DataFrame, df_filteredpmt: pd.DataFrame):
        """Écrit le résumé exécutif optimisé"""
        summary_data = self._create_executive_summary(dfpmt, df_filteredpmt)
        df_summary = pd.DataFrame(summary_data)
        self._write_safe(writer, 'Résumé Exécutif', df_summary)

    def _write_detailed_kpis(self, writer, dfpmt: pd.DataFrame, df_filteredpmt: pd.DataFrame, ts: str):
        """Écrit les KPIs détaillés optimisés"""
        kpis_data = self._create_detailed_kpis(dfpmt, df_filteredpmt, ts)
        df_kpis = pd.DataFrame(kpis_data)
        self._write_safe(writer, 'KPIs Détail', df_kpis)

    def _write_grouped_analyses(self, writer, dfpmt: pd.DataFrame):
        """Écrit toutes les analyses groupées en une passe optimisée"""
        analyses = []
        
        # Analyse par statut
        if 'Statut' in dfpmt.columns:
            status_analysis = self._analyze_by_status_optimized(dfpmt)
            if not status_analysis.empty:
                self._write_safe(writer, 'Analyse par Statut', status_analysis, index=True)
                analyses.append(('Statut', status_analysis))
        
        # Analyse par opérateur
        if 'Operator' in dfpmt.columns:
            operator_analysis = self._analyze_by_operator_optimized(dfpmt)
            if not operator_analysis.empty:
                self._write_safe(writer, 'Par Opérateur', operator_analysis, index=True)
                analyses.append(('Operator', operator_analysis))
        
        # Analyse par marchand
        if 'Merchant Name' in dfpmt.columns:
            merchant_analysis = self._analyze_by_merchant_optimized(dfpmt)
            if not merchant_analysis.empty:
                self._write_safe(writer, 'Par Marchand', merchant_analysis, index=True)
                analyses.append(('Merchant', merchant_analysis))
        
        return analyses

    def _write_problematic_transactions(self, writer, dfpmt: pd.DataFrame, df_filteredpmt: pd.DataFrame):
        """Écrit les transactions problématiques optimisées"""
        problematic = self._identify_problematic_transactions_optimized(dfpmt, df_filteredpmt)
        for sheet_name, data in problematic.items():
            if not data.empty and len(data) <= EXCEL_MAX_ROWS:
                self._write_safe(writer, sheet_name, data)

    def _write_logs_and_metadata(self, writer, dfpmt: pd.DataFrame, df_filteredpmt: pd.DataFrame, 
                                ts: str, processor_name: str):
        """Écrit les logs et métadonnées"""
        # Journal de réconciliation
        log_df = self._create_reconciliation_log_optimized(dfpmt, df_filteredpmt, ts)
        if not log_df.empty:
            self._write_safe(writer, 'Journal Réconciliation', log_df)
        
        # Statistiques quotidiennes
        daily_stats = self._create_daily_statistics_optimized(dfpmt)
        if not daily_stats.empty:
            self._write_safe(writer, 'Stats Quotidiennes', daily_stats, index=True)
        
        # Métadonnées
        metadata_df = self._create_metadata_optimized(dfpmt, processor_name)
        self._write_safe(writer, 'Métadonnées', metadata_df)

    # ------------------------------------------------------------------
    # -------------------- OPTIMIZED CALCULATIONS -----------------------
    # ------------------------------------------------------------------

    def _precompute_aggregations(self, dfpmt: pd.DataFrame, df_filteredpmt: pd.DataFrame):
        """Pré-calculer les agrégations fréquemment utilisées"""
        cache = {}
        
        # Calculs de base
        cache['total_transactions'] = len(dfpmt)
        cache['total_amount'] = dfpmt['Montant'].sum() if 'Montant' in dfpmt.columns else 0
        
        # Statuts pré-calculés
        if 'Statut' in dfpmt.columns:
            status_counts = dfpmt['Statut'].value_counts()
            cache['success_count'] = status_counts.get('SUCCESS', 0)
            cache['pending_count'] = status_counts.get('PENDING', 0)
            cache['failed_count'] = status_counts.get('FAILED', 0)
        
        # Transactions matchées
        if 'OP' in df_filteredpmt.columns:
            cache['matched_count'] = df_filteredpmt['OP'].sum()
            cache['matched_df'] = dfpmt[dfpmt['OP'] == 1] if 'OP' in dfpmt.columns else pd.DataFrame()
        
        # Dates
        if 'Date' in dfpmt.columns:
            cache['first_date'] = dfpmt['Date'].min()
            cache['last_date'] = dfpmt['Date'].max()
        
        self._cache = cache

    def _create_executive_summary(self, dfpmt: pd.DataFrame, df_filteredpmt: pd.DataFrame) -> Dict:
        """Version optimisée du résumé exécutif"""
        cache = self._cache
        
        # Utiliser les valeurs du cache
        total_transactions = cache.get('total_transactions', 0)
        matched_count = cache.get('matched_count', 0)
        total_amount = cache.get('total_amount', 0)
        success_count = cache.get('success_count', 0)
        
        # Calculs rapides
        reconciliation_rate = (matched_count / total_transactions * 100) if total_transactions > 0 else 0
        success_rate = (success_count / total_transactions * 100) if total_transactions > 0 else 0
        avg_amount = (total_amount / total_transactions) if total_transactions > 0 else 0
        
        return {
            'Métrique': [
                'Date du rapport',
                'Total des transactions',
                'Transactions matchées',
                'Taux de réconciliation',
                'Montant total',
                'Transactions SUCCESS',
                'Taux de succès',
                'Transactions PENDING',
                'Transactions FAILED',
                'Montant moyen',
                'Première transaction',
                'Dernière transaction'
            ],
            'Valeur': [
                datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
                f"{total_transactions:,}",
                f"{matched_count:,}",
                f"{reconciliation_rate:.2f}%",
                f"{total_amount:,.0f} XOF",
                f"{success_count:,}",
                f"{success_rate:.2f}%",
                f"{cache.get('pending_count', 0):,}",
                f"{cache.get('failed_count', 0):,}",
                f"{avg_amount:,.0f} XOF",
                cache.get('first_date', 'N/A'),
                cache.get('last_date', 'N/A')
            ],
            'Description': [
                'Date et heure de génération du rapport',
                'Nombre total de transactions PMT',
                'Transactions retrouvées chez le partenaire',
                'Pourcentage de transactions réconciliées',
                'Montant total traité',
                'Transactions avec statut SUCCESS',
                'Taux de réussite',
                'Transactions en attente',
                'Transactions échouées',
                'Montant moyen par transaction',
                'Date première transaction',
                'Date dernière transaction'
            ]
        }

    def _create_detailed_kpis(self, dfpmt: pd.DataFrame, df_filteredpmt: pd.DataFrame, ts: str) -> Dict:
        """Version optimisée des KPIs détaillés"""
        cache = self._cache
        matched_df = cache.get('matched_df', pd.DataFrame())
        total_amount = cache.get('total_amount', 0)
        
        # Pré-calculer les valeurs
        if not matched_df.empty:
            matched_amount = matched_df['Montant'].sum() if 'Montant' in matched_df.columns else 0
            success_matched = matched_df[matched_df['Statut'] == 'SUCCESS'].shape[0] if 'Statut' in matched_df.columns else 0
            pending_matched = matched_df[matched_df['Statut'] == 'PENDING'].shape[0] if 'Statut' in matched_df.columns else 0
            failed_matched = matched_df[matched_df['Statut'] == 'FAILED'].shape[0] if 'Statut' in matched_df.columns else 0
            total_matched = len(matched_df)
        else:
            matched_amount = success_matched = pending_matched = failed_matched = total_matched = 0
        
        # Calculer toutes les valeurs d'un coup
        values = [
            f"{(len(matched_df)/len(dfpmt)*100):.2f}%" if len(dfpmt) else "0%",
            f"{self._calculate_data_quality_score_optimized(dfpmt):.2f}%",
            f"{(success_matched/total_matched*100):.2f}%" if total_matched else "0%",
            f"{(pending_matched/total_matched*100):.2f}%" if total_matched else "0%",
            f"{(failed_matched/total_matched*100):.2f}%" if total_matched else "0%",
            f"{(matched_amount/total_amount*100):.2f}%" if total_amount else "0%",
            f"{len(dfpmt)/dfpmt['Date'].nunique():.1f}" if 'Date' in dfpmt.columns and dfpmt['Date'].nunique() > 0 else "0",
            f"{self._calculate_efficiency_score_optimized(dfpmt, matched_df):.2f}%",
            f"{self._calculate_financial_accuracy_optimized(total_amount, matched_amount):.2f}%"
        ]
        
        return {
            'KPI': [
                'Reconciliation Rate',
                'Data Quality Score',
                'Success Match Rate',
                'Pending Match Rate',
                'Failed Match Rate',
                'Volume Accuracy',
                'Transaction Velocity',
                'Operational Efficiency',
                'Financial Accuracy'
            ],
            'Value': values,
            'Target': [
                '>95%', '>90%', '>98%', '<2%', '<1%', '>97%', '>50', '>85%', '>99.5%'
            ],
            'Status': [
                self._kpi_status(len(matched_df)/len(dfpmt)*100 if len(dfpmt) else 0, 95, 80),
                self._kpi_status(self._calculate_data_quality_score_optimized(dfpmt), 90, 70),
                self._kpi_status((success_matched/total_matched*100) if total_matched else 0, 98, 90),
                self._kpi_status(100 - ((pending_matched/total_matched*100) if total_matched else 0), 98, 95),
                self._kpi_status(100 - ((failed_matched/total_matched*100) if total_matched else 0), 99, 97),
                self._kpi_status((matched_amount/total_amount*100) if total_amount else 0, 97, 90),
                self._kpi_status(len(dfpmt)/dfpmt['Date'].nunique() if 'Date' in dfpmt.columns and dfpmt['Date'].nunique() > 0 else 0, 50, 30),
                self._kpi_status(self._calculate_efficiency_score_optimized(dfpmt, matched_df), 85, 70),
                self._kpi_status(self._calculate_financial_accuracy_optimized(total_amount, matched_amount), 99.5, 98)
            ]
        }

    # ------------------------------------------------------------------
    # -------------------- OPTIMIZED ANALYSES --------------------------
    # ------------------------------------------------------------------

    def _analyze_by_status_optimized(self, dfpmt: pd.DataFrame) -> pd.DataFrame:
        """Version optimisée de l'analyse par statut"""
        if 'Statut' not in dfpmt.columns or 'Montant' not in dfpmt.columns:
            return pd.DataFrame()
        
        # Utiliser agg avec des fonctions numpy pour plus de vitesse
        analysis = dfpmt.groupby('Statut').agg(
            Count=('Transaction ID', 'size'),  # size est plus rapide que count
            Total_Amount=('Montant', 'sum'),
            Avg_Amount=('Montant', 'mean'),
            Min_Amount=('Montant', 'min'),
            Max_Amount=('Montant', 'max')
        )
        
        # Ajouter le pourcentage
        total = len(dfpmt)
        analysis['Percentage'] = (analysis['Count'] / total * 100).round(2).astype(str) + '%'
        
        # Formatter les montants en une seule opération
        amount_cols = ['Total_Amount', 'Avg_Amount', 'Min_Amount', 'Max_Amount']
        for col in amount_cols:
            analysis[col] = analysis[col].apply(lambda x: f"{x:,.0f} XOF")
        
        return analysis

    def _analyze_by_operator_optimized(self, dfpmt: pd.DataFrame) -> pd.DataFrame:
        """Version optimisée de l'analyse par opérateur"""
        if 'Operator' not in dfpmt.columns:
            return pd.DataFrame()
        
        # Pré-calculer les totaux pour éviter les recalculs
        total_transactions = len(dfpmt)
        
        # Créer un dictionnaire pour les calculs rapides
        operator_analysis = dfpmt.groupby('Operator').agg(
            Transactions=('Transaction ID', 'size'),
            Volume=('Montant', 'sum'),
            Avg_Transaction=('Montant', 'mean')
        )
        
        # Ajouter les taux de statut en une passe
        for status in ['SUCCESS', 'PENDING', 'FAILED']:
            if 'Statut' in dfpmt.columns:
                status_counts = dfpmt[dfpmt['Statut'] == status].groupby('Operator').size()
                operator_analysis[f'{status}_Count'] = status_counts
                operator_analysis[f'{status}_Rate'] = (status_counts / operator_analysis['Transactions'] * 100).round(2)
        
        # Calculer les pourcentages
        operator_analysis['Percentage'] = (operator_analysis['Transactions'] / total_transactions * 100).round(2).astype(str) + '%'
        
        # Formatter
        operator_analysis['Volume'] = operator_analysis['Volume'].apply(lambda x: f"{x:,.0f} XOF")
        operator_analysis['Avg_Transaction'] = operator_analysis['Avg_Transaction'].apply(lambda x: f"{x:,.0f} XOF")
        
        return operator_analysis

    def _analyze_by_merchant_optimized(self, dfpmt: pd.DataFrame) -> pd.DataFrame:
        """Version optimisée de l'analyse par marchand"""
        if 'Merchant Name' not in dfpmt.columns:
            return pd.DataFrame()
        
        merchant_analysis = dfpmt.groupby('Merchant Name').agg(
            Transactions=('Transaction ID', 'size'),
            Volume=('Montant', 'sum'),
            Avg_Transaction=('Montant', 'mean')
        )
        
        # Ajouter les comptes de statut
        for status in ['SUCCESS', 'PENDING', 'FAILED']:
            if 'Statut' in dfpmt.columns:
                status_counts = dfpmt[dfpmt['Statut'] == status].groupby('Merchant Name').size()
                merchant_analysis[f'{status}_Count'] = status_counts
        
        # Calculer le taux de succès
        merchant_analysis['Success_Rate'] = (merchant_analysis.get('SUCCESS_Count', 0) / 
                                           merchant_analysis['Transactions'] * 100).round(2)
        
        # Formatter
        merchant_analysis['Volume'] = merchant_analysis['Volume'].apply(lambda x: f"{x:,.0f} XOF")
        merchant_analysis['Avg_Transaction'] = merchant_analysis['Avg_Transaction'].apply(lambda x: f"{x:,.0f} XOF")
        
        return merchant_analysis.fillna(0)

    # ------------------------------------------------------------------
    # ------------------ OPTIMIZED PROBLEMATIC TX -----------------------
    # ------------------------------------------------------------------

    def _identify_problematic_transactions_optimized(self, dfpmt: pd.DataFrame, 
                                                    df_filteredpmt: pd.DataFrame) -> Dict[str, pd.DataFrame]:
        """Version optimisée de l'identification des transactions problématiques"""
        problematic = {}
        
        # Utiliser des masques booléens pour plus de vitesse
        if 'OP' in dfpmt.columns and 'Statut' in dfpmt.columns:
            op_mask = dfpmt['OP'] == 1
            status_success = dfpmt['Statut'] == 'SUCCESS'
            status_pending = dfpmt['Statut'] == 'PENDING'
            status_failed = dfpmt['Statut'] == 'FAILED'
            
            problematic['FAILED_to_SUCCESS'] = dfpmt[status_failed & op_mask]
            problematic['PENDING_to_SUCCESS'] = dfpmt[status_pending & op_mask]
            problematic['SUCCESS_absents'] = dfpmt[status_success & ~op_mask]
        
        # Montants suspects avec calcul vectorisé
        if 'Montant' in dfpmt.columns:
            amounts = dfpmt['Montant'].to_numpy()
            avg = np.mean(amounts)
            std = np.std(amounts)
            threshold = avg + (3 * std)
            problematic['Montants_suspects'] = dfpmt[amounts > threshold]
        
        return problematic

    # ------------------------------------------------------------------
    # -------------------- OPTIMIZED LOGS ------------------------------
    # ------------------------------------------------------------------

    def _create_reconciliation_log_optimized(self, dfpmt: pd.DataFrame, 
                                           df_filteredpmt: pd.DataFrame, 
                                           ts: str) -> pd.DataFrame:
        """Version optimisée du journal de réconciliation"""
        if df_filteredpmt.empty:
            return pd.DataFrame()
        
        # Créer les logs avec des opérations vectorisées
        log_data = {
            'Transaction_ID': df_filteredpmt.get('Transaction ID', ''),
            'Statut_PMT': df_filteredpmt.get('Statut', ''),
            'Statut_Partenaire': df_filteredpmt.get('STATUTOP', ''),
            'Montant_PMT': df_filteredpmt.get('Montant', 0),
            'Montant_Partenaire': df_filteredpmt.get('MONTANT', 0),
            'Date_PMT': df_filteredpmt.get('Date', ''),
            'Date_Partenaire': df_filteredpmt.get('DATEOP', ''),
            'Match_Type': 'Exact',
            'Notes': ''
        }
        
        log_df = pd.DataFrame(log_data)
        
        # Ajouter les non-matchés si nécessaire
        if 'IFUTUR' in dfpmt.columns:
            non_matched = dfpmt[dfpmt['IFUTUR'] == 0]
            if not non_matched.empty:
                non_matched_log = pd.DataFrame({
                    'Transaction_ID': non_matched.get('Transaction ID', ''),
                    'Statut_PMT': non_matched.get('Statut', ''),
                    'Statut_Partenaire': 'ABSENT',
                    'Montant_PMT': non_matched.get('Montant', 0),
                    'Montant_Partenaire': 0,
                    'Date_PMT': non_matched.get('Date', ''),
                    'Date_Partenaire': '',
                    'Match_Type': 'Non-Matché',
                    'Notes': 'Transaction absente chez le partenaire'
                })
                log_df = pd.concat([log_df, non_matched_log], ignore_index=True)
        
        return log_df

    # ------------------------------------------------------------------
    # ----------------- OPTIMIZED DAILY STATISTICS ---------------------
    # ------------------------------------------------------------------

    def _create_daily_statistics_optimized(self, dfpmt: pd.DataFrame) -> pd.DataFrame:
        """Version optimisée des statistiques quotidiennes"""
        if 'Date' not in dfpmt.columns:
            return pd.DataFrame()
        
        # Utiliser des agrégations optimisées
        daily_stats = dfpmt.groupby('Date').agg(
            Transactions=('Transaction ID', 'size'),
            Volume=('Montant', 'sum'),
            Success_Count=('Statut', lambda x: (x == 'SUCCESS').sum()),
            Pending_Count=('Statut', lambda x: (x == 'PENDING').sum()),
            Failed_Count=('Statut', lambda x: (x == 'FAILED').sum()),
            Avg_Amount=('Montant', 'mean'),
            Min_Amount=('Montant', 'min'),
            Max_Amount=('Montant', 'max')
        )
        
        # Calculer le taux de succès
        daily_stats['Success_Rate'] = (daily_stats['Success_Count'] / 
                                     daily_stats['Transactions'] * 100).round(2)
        
        # Formatter en une seule passe
        amount_cols = ['Volume', 'Avg_Amount', 'Min_Amount', 'Max_Amount']
        for col in amount_cols:
            if col in daily_stats.columns:
                daily_stats[col] = daily_stats[col].apply(lambda x: f"{x:,.0f} XOF")
        
        return daily_stats

    # ------------------------------------------------------------------
    # ------------------- OPTIMIZED SCORES -----------------------------
    # ------------------------------------------------------------------

    def _calculate_data_quality_score_optimized(self, df: pd.DataFrame) -> float:
        """Version optimisée du calcul du score de qualité"""
        if df.empty:
            return 0
        
        score = 100
        
        # Calculer les nulls avec numpy pour plus de vitesse
        null_pct = df.isnull().sum().sum() / (df.size) * 100
        score -= null_pct * 0.5
        
        # Calculer les doublons
        dup_pct = df.duplicated().sum() / len(df) * 100
        score -= dup_pct
        
        # Vérifier les montants
        if 'Montant' in df.columns:
            try:
                # Utiliser pandas.to_numeric pour plus de vitesse
                pd.to_numeric(df['Montant'])
            except Exception:
                score -= 10
        
        return max(0, min(100, score))

    def _calculate_efficiency_score_optimized(self, dfpmt: pd.DataFrame, 
                                            matched_df: pd.DataFrame) -> float:
        """Version optimisée du calcul du score d'efficacité"""
        if len(dfpmt) == 0:
            return 0
        
        match_rate = len(matched_df) / len(dfpmt) * 100
        
        if len(matched_df) == 0:
            success_rate = 0
        else:
            success_rate = (matched_df['Statut'] == 'SUCCESS').sum() / len(matched_df) * 100
        
        return (match_rate * 0.6 + success_rate * 0.4)

    def _calculate_financial_accuracy_optimized(self, total_pmt: float, 
                                              total_matched: float) -> float:
        """Version optimisée du calcul de la précision financière"""
        if total_pmt == 0:
            return 0
        
        return min(100, (total_matched / total_pmt) * 100)

    # ------------------------------------------------------------------
    # -------------------- OPTIMIZED METADATA --------------------------
    # ------------------------------------------------------------------

    def _create_metadata_optimized(self, dfpmt: pd.DataFrame, 
                                 processor_name: str) -> pd.DataFrame:
        """Version optimisée des métadonnées"""
        cache = self._cache
        
        metadata = {
            'Paramètre': [
                'Nom du rapport',
                'Date de génération',
                'Processeur utilisé',
                'Fichier PMT - Lignes',
                'Fichier PMT - Colonnes',
                'Période couverte',
                'Dernière mise à jour',
                'Version de l\'application',
                'Auteur',
                'Contact support'
            ],
            'Valeur': [
                f'Rapport_Reconciliation_{self.date_str}',
                datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
                processor_name,
                cache.get('total_transactions', 0),
                len(dfpmt.columns),
                f"{cache.get('first_date', 'N/A')} au {cache.get('last_date', 'N/A')}",
                datetime.now().strftime("%d/%m/%Y"),
                'V1.0.0',
                'Équipe Réconciliation',
                'support-reconciliation@entreprise.com'
            ]
        }
        
        return pd.DataFrame(metadata)

    # ------------------------------------------------------------------
    # ---------------------- HELPER FUNCTIONS --------------------------
    # ------------------------------------------------------------------

    def _kpi_status(self, value: float, good_threshold: float, 
                   warn_threshold: float) -> str:
        """Retourne le statut d'un KPI"""
        if value >= good_threshold:
            return '✅'
        elif value >= warn_threshold:
            return '⚠️'
        return '❌'


# ----------------------------------------------------------------------
# --------------------------- RAPPORT RAPIDE ---------------------------
# ----------------------------------------------------------------------

def create_quick_report(dfpmt: pd.DataFrame, df_filteredpmt: pd.DataFrame) -> io.BytesIO:
    """Crée un rapport rapide optimisé"""
    # Pré-calculer les valeurs
    total_transactions = len(dfpmt)
    matched_count = df_filteredpmt['OP'].sum() if 'OP' in df_filteredpmt.columns else 0
    total_amount = dfpmt['Montant'].sum() if 'Montant' in dfpmt.columns else 0
    
    # Calculer le taux
    recon_rate = (matched_count / total_transactions * 100) if total_transactions > 0 else 0
    
    report_data = {
        'Résumé': [
            'Total Transactions',
            'Transactions Matchées',
            'Taux de Réconciliation',
            'Montant Total',
            'Date du Rapport'
        ],
        'Valeur': [
            total_transactions,
            matched_count,
            f"{recon_rate:.2f}%",
            f"{total_amount:,.0f} XOF",
            datetime.now().strftime("%d/%m/%Y %H:%M")
        ]
    }
    
    df_report = pd.DataFrame(report_data)
    
    output = io.BytesIO()
    df_report.to_csv(output, index=False, encoding='utf-8')
    output.seek(0)
    
    return output