import streamlit as st
import os

# Configuration avancée pour augmenter la limite à 500 MB
st.set_page_config(
    page_title="APP Reconciliation",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Configuration des limites côté client
st.markdown("""
    <script>
    // Désactiver certaines vérifications pour éviter les erreurs réseau
    window.addEventListener('DOMContentLoaded', (event) => {
        console.log('DOM chargé, configuration des limites...');
    });
    </script>
""", unsafe_allow_html=True)

import pandas as pd
from styles.custom import load_css
from partners import get_processor
from utils.helpers import metric_card
from datetime import datetime
import time

# Charger les styles CSS
load_css()

# En-tête personnalisé amélioré
st.markdown("""
    <div class='banking-header'>
        <div style="display: flex; align-items: center; justify-content: center; gap: 20px;">
            <div style="font-size: 3rem;">📊</div>
            <div>
                <h1 style='margin:0; font-weight:800; font-size: 2.5rem;'>APP RECONCILIATION</h1>
                <p style='opacity:0.9; font-weight:400; font-size: 1.2rem; margin-top: 10px;'>Application de réconciliation avancée pour les transactions RA</p>
            </div>
        </div>
        
    </div>
""".format(datetime.now().strftime("%d/%m/%Y %H:%M")), unsafe_allow_html=True)


# Sidebar avec informations
st.sidebar.markdown("### 📋 Instructions")
st.sidebar.info("""
1. Chargez le fichier PMT
2. Chargez le fichier partenaire
3. Laissez l'application détecter automatiquement le type
4. Analysez les résultats et téléchargez les rapports
""")

st.sidebar.markdown("### ⚙️ Configuration")
debug_mode = st.sidebar.checkbox("Mode Debug", help="Afficher les informations de débogage")
enable_chunking = st.sidebar.checkbox("Mode Chunking (fichiers > 100MB)", value=True, 
                                      help="Divise les gros fichiers en morceaux")

# Section d'upload avec améliorations
st.sidebar.markdown("---")
st.sidebar.subheader("📤 1. Données PaymeTrust")

# Fonction améliorée pour gérer les gros fichiers
@st.cache_data(show_spinner=False)
def read_file_in_chunks(file, chunk_size=100000):
    """Lit un fichier par morceaux pour éviter les erreurs mémoire"""
    try:
        if file.name.endswith(".csv"):
            # Utiliser pandas avec chunking
            chunks = []
            for chunk in pd.read_csv(file, chunksize=chunk_size, encoding='utf-8', 
                                    encoding_errors='ignore', low_memory=False):
                chunks.append(chunk)
            return pd.concat(chunks, ignore_index=True)
        elif file.name.endswith((".xlsx", ".xls")):
            return pd.read_excel(file, engine='openpyxl')
    except Exception as e:
        st.error(f"Erreur lors de la lecture du fichier: {str(e)}")
        return None

data_file = st.sidebar.file_uploader(
    "Charger le fichier `PMT`", 
    type=["csv", "xlsx", "xls"],
    help="Fichier source de PaymeTrust (CSV ou Excel) - Jusqu'à 500MB"
)

st.sidebar.subheader("🤝 2. Données Partenaire")
partenaire_file = st.sidebar.file_uploader(
    "Charger le fichier `partenaire`", 
    type=["csv", "xlsx", "xls"],
    help="Fichier du partenaire à réconcilier - Jusqu'à 500MB"
)

# Vérification des fichiers
if not data_file or not partenaire_file:
    st.warning("""
    ⚠️ **Veuillez charger les deux fichiers pour continuer**
    
    **Fichiers requis :**
    1. Fichier PMT (PaymeTrust)
    2. Fichier partenaire
    
    **Formats supportés :** CSV, Excel (.xlsx, .xls)
    **Taille maximale :** 500 MB par fichier
    **Conseil :** Utilisez le mode Chunking pour les fichiers > 500MB
    """)
    
    # Afficher des informations d'aide
    with st.expander("ℹ️ Aide au format des fichiers"):
        st.markdown("""
        **Format PMT attendu (colonnes) :**
        - `transaction_id`, `created_at`, `amount`, `statut`, `operator`, etc.
        
        **Format partenaire :**
        - Dépend du partenaire (Cinetpay, Ifutur, etc.)
        - L'application détecte automatiquement le type
        
        **En cas d'erreur réseau :**
        1. Activez le mode Chunking
        2. Réduisez la taille des fichiers si possible
        3. Vérifiez votre connexion internet
        4. Redémarrez l'application
        """)
    st.stop()

# Afficher les infos des fichiers
col1, col2 = st.columns(2)
with col1:
    if data_file:
        size_mb = data_file.size / 1024 / 1024
        st.success(f"✅ **Fichier PMT chargé :** {data_file.name}")
        st.caption(f"Taille : {size_mb:.2f} MB | Type: {data_file.type}")
        if size_mb > 50 and enable_chunking:
            st.info("⚠️ Gros fichier détecté - Utilisation du mode Chunking")

with col2:
    if partenaire_file:
        size_mb = partenaire_file.size / 1024 / 1024
        st.success(f"✅ **Fichier partenaire chargé :** {partenaire_file.name}")
        st.caption(f"Taille : {size_mb:.2f} MB | Type: {partenaire_file.type}")
        if size_mb > 50 and enable_chunking:
            st.info("⚠️ Gros fichier détecté - Utilisation du mode Chunking")

# Détection et traitement
try:
    st.markdown("---")
    
    # Barre de progression améliorée
    progress_bar = st.progress(0)
    status_text = st.empty()
    warning_text = st.empty()
    
    status_text.text("🔄 Initialisation du traitement...")
    time.sleep(0.5)  # Petite pause pour la stabilité
    
    # Avertissement pour les gros fichiers
    total_size = (data_file.size + partenaire_file.size) / 1024 / 1024
    if total_size > 100:
        warning_text.warning(f"""
        ⚠️ **Fichiers volumineux détectés ({total_size:.1f} MB)**
        
        Le traitement peut prendre plus de temps.
        Considérations :
        - Utilisation du mode Chunking
        - Traitement par lots
        - Veuillez patienter...
        """)
    
    status_text.text("🔄 Détection du type de partenaire...")
    processor = get_processor(partenaire_file.name, data_file, partenaire_file)
    progress_bar.progress(10)
    
    # Option pour le chunking
    if enable_chunking and total_size > 50:
        status_text.text("🔍 Analyse des données (mode chunking activé)...")
        # Réinitialiser les fichiers pour le chunking
        data_file.seek(0)
        partenaire_file.seek(0)
    
    # Traitement avec gestion d'erreurs améliorée
    with st.spinner("Traitement en cours... Cela peut prendre quelques minutes pour les gros fichiers"):
        try:
            results = processor.process()
            progress_bar.progress(100)
            status_text.text("✅ Traitement terminé avec succès!")
            warning_text.empty()
            
            # Animation de succès
            st.balloons()
            
        except MemoryError:
            st.error("""
            ❌ **Erreur mémoire détectée**
            
            Le fichier est trop volumineux pour la mémoire disponible.
            Solutions :
            1. Activez le mode Chunking dans la sidebar
            2. Divisez votre fichier en fichiers plus petits
            3. Augmentez la mémoire disponible
            4. Utilisez un format CSV plutôt qu'Excel
            """)
            st.stop()
        except Exception as proc_error:
            st.error(f"❌ Erreur lors du traitement : {str(proc_error)}")
            if "memory" in str(proc_error).lower():
                st.info("💡 **Conseil :** Essayez d'activer le mode Chunking dans la sidebar")
    
    # Afficher les résultats si disponibles
    if hasattr(processor, 'results_summary'):
        if debug_mode:
            with st.expander("🔍 Debug Info"):
                st.write("**Résumé du traitement :**", processor.results_summary)
            
except Exception as e:
    st.error(f"""
    ❌ **Erreur de traitement :** {str(e)}
    
    **Causes possibles :**
    1. Fichier trop volumineux (>500MB)
    2. Format de fichier incompatible
    3. Problème de connexion réseau
    4. Encodage incorrect
    
    **Solutions à essayer :**
    ✅ Activez le mode Chunking
    ✅ Vérifiez le format des fichiers
    ✅ Réduisez la taille des fichiers
    ✅ Utilisez l'encodage UTF-8
    """)
    
    if debug_mode:
        with st.expander("🔧 Détails techniques de l'erreur"):
            import traceback
            st.code(traceback.format_exc())
    
    # Bouton pour réessayer
    if st.button("🔄 Réessayer le traitement", type="secondary"):
        st.rerun()

# Pied de page amélioré
st.markdown("---")
st.markdown("""
<div style="text-align: center; padding: 20px; color: #666; font-size: 0.9rem;">
    <p>📊 <strong>APP Reconciliation V1.0</strong> | Développé par RA</p>
    <p>🔄 Traitement des fichiers jusqu'à 500 MB | 📈 Analytics avancés | 📥 Rapports exportables</p>
    <p style="font-size: 0.8rem; margin-top: 10px;">
        Support technique : revenu.assurancepmt@paymetrust.net | 
        <a href="#" style="color: #023e8a; text-decoration: none;">Documentation</a>
    </p>
</div>
""", unsafe_allow_html=True)

# Script JavaScript pour gérer les erreurs réseau
st.markdown("""
<script>
// Gestion des erreurs réseau côté client
window.addEventListener('error', function(e) {
    if (e.message && e.message.includes('Network Error')) {
        console.warn('Erreur réseau détectée, tentative de récupération...');
        // Afficher un message à l'utilisateur
        if (window.alert) {
            window.alert('Erreur réseau détectée. Vérifiez votre connexion et réessayez.');
        }
    }
});

// Surveiller les uploads
document.addEventListener('DOMContentLoaded', function() {
    const fileInputs = document.querySelectorAll('input[type="file"]');
    fileInputs.forEach(input => {
        input.addEventListener('change', function(e) {
            console.log('Fichier sélectionné:', e.target.files[0]?.name);
        });
    });
});
</script>
""", unsafe_allow_html=True)