import streamlit as st

def load_css():
    st.markdown("""
    <style>
        /* SIDEBAR BLANCHE AVEC TEXTE NOIR */
        section[data-testid="stSidebar"] {
            background-color: white !important;
            border-right: 1px solid #e0e0e0;
        }
        
        /* TEXTE NOIR DANS LA SIDEBAR */
        section[data-testid="stSidebar"] div,
        section[data-testid="stSidebar"] label,
        section[data-testid="stSidebar"] p,
        section[data-testid="stSidebar"] span,
        section[data-testid="stSidebar"] h1,
        section[data-testid="stSidebar"] h2,
        section[data-testid="stSidebar"] h3,
        section[data-testid="stSidebar"] h4,
        section[data-testid="stSidebar"] h5,
        section[data-testid="stSidebar"] h6 {
            color: #000000 !important;
        }
        
        /* CHECKBOX, RADIO, SELECTBOX - TEXTE NOIR */
        section[data-testid="stSidebar"] .stCheckbox label,
        section[data-testid="stSidebar"] .stRadio label,
        section[data-testid="stSidebar"] .stSelectbox label {
            color: #000000 !important;
            font-weight: 500 !important;
        }
        
        /* FILE UPLOADER - TEXTE NOIR */
        section[data-testid="stSidebar"] .stFileUploader label {
            color: #000000 !important;
            font-weight: 600 !important;
            font-size: 1rem !important;
        }
        
        section[data-testid="stSidebar"] .stFileUploader p {
            color: #666666 !important;
            font-size: 0.9rem !important;
        }
        
        /* BOUTONS DANS LA SIDEBAR */
        section[data-testid="stSidebar"] .stButton > button {
            background-color: #3772FF !important;
            color: white !important;
            border: none;
            padding: 0.6rem 1.2rem;
            border-radius: 6px;
            font-weight: 500;
        }
        
        /* ALERTES DANS LA SIDEBAR */
        section[data-testid="stSidebar"] .stAlert,
        section[data-testid="stSidebar"] .stInfo,
        section[data-testid="stSidebar"] .stWarning,
        section[data-testid="stSidebar"] .stSuccess,
        section[data-testid="stSidebar"] .stError {
            background-color: #f8f9fa !important;
            border-left: 4px solid #3772FF !important;
            color: #000000 !important;
        }
        
        /* INPUTS DANS LA SIDEBAR */
        section[data-testid="stSidebar"] .stTextInput input,
        section[data-testid="stSidebar"] .stNumberInput input,
        section[data-testid="stSidebar"] .stTextArea textarea {
            background-color: white !important;
            color: #000000 !important;
            border: 1px solid #dee2e6 !important;
        }
        
        /* SÉPARATEURS DANS LA SIDEBAR */
        section[data-testid="stSidebar"] hr {
            border-color: #e0e0e0 !important;
            margin: 1.5rem 0 !important;
        }
        
        /* TITRES DANS LA SIDEBAR */
        section[data-testid="stSidebar"] h1,
        section[data-testid="stSidebar"] h2,
        section[data-testid="stSidebar"] h3 {
            color: #001233 !important;
            font-weight: 700 !important;
        }
        
        /* HEADER PRINCIPAL AVEC VOS COULEURS */
        .banking-header {
            background: linear-gradient(135deg, #001233 0%, #3772FF 100%);
            padding: 2rem;
            border-radius: 10px;
            margin-bottom: 2rem;
            color: white;
            text-align: center;
            box-shadow: 0 4px 12px rgba(55, 114, 255, 0.2);
        }
        
        .banking-header h1 {
            font-size: 2.2rem !important;
            font-weight: 800 !important;
            margin-bottom: 0.5rem !important;
        }
        
        .banking-header p {
            font-size: 1.1rem !important;
            opacity: 0.95;
            margin-bottom: 0 !important;
        }
        
        /* METRIC CARDS */
        .metrics-grid-4 {
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 1.2rem;
            margin: 2rem 0;
        }
        
        .metric-card-4 {
            background: linear-gradient(145deg, #ffffff 0%, #f8faff 100%);
            border-radius: 14px;
            padding: 1.6rem 1.2rem;
            border: 2px solid #e6eeff;
            box-shadow: 0 5px 15px rgba(55, 114, 255, 0.1);
            transition: all 0.3s ease;
            display: flex;
            flex-direction: column;
            justify-content: center;
            align-items: center;
            text-align: center;
            min-height: 150px;
            position: relative;
            overflow: hidden;
        }
        
        .metric-card-4:hover {
            transform: translateY(-3px);
            box-shadow: 0 8px 25px rgba(55, 114, 255, 0.15);
            border-color: #3772FF;
        }
        
        .metric-card-4::before {
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            width: 100%;
            height: 4px;
            background: linear-gradient(90deg, #001233 0%, #3772FF 100%);
        }
        
        .metric-title-4 {
            color: #001233 !important;
            font-size: 0.85rem !important;
            font-weight: 700 !important;
            margin: 0 0 0.8rem 0 !important;
            text-transform: uppercase;
            letter-spacing: 0.8px;
            opacity: 0.85;
            line-height: 1.3;
        }
        
        .metric-value-4 {
            color: #001233 !important;
            font-size: 2.3rem !important;
            font-weight: 900 !important;
            margin: 0.3rem 0 !important;
            line-height: 1.1;
            background: linear-gradient(135deg, #001233 0%, #3772FF 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
            text-shadow: 0 2px 4px rgba(55, 114, 255, 0.1);
        }
        
        .metric-subtitle-4 {
            color: #666 !important;
            font-size: 0.75rem !important;
            font-weight: 500 !important;
            margin: 0.5rem 0 0 0 !important;
            opacity: 0.8;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }
        
        .metric-icon-4 {
            position: absolute;
            bottom: 0.8rem;
            right: 0.8rem;
            font-size: 1.5rem;
            opacity: 0.15;
        }
        
        /* RESPONSIVE */
        @media (max-width: 768px) {
            .metrics-grid-4 {
                grid-template-columns: repeat(2, 1fr);
                gap: 1rem;
            }
            
            .metric-card-4 {
                padding: 1.3rem 1rem;
                min-height: 130px;
            }
            
            .metric-value-4 {
                font-size: 1.9rem !important;
            }
            
            .metric-title-4 {
                font-size: 0.8rem !important;
            }
        }
        
        /* BOUTONS PRINCIPAUX */
        .stButton > button {
            background: linear-gradient(135deg, #3772FF 0%, #2a5bd9 100%);
            color: white;
            border: none;
            padding: 0.7rem 1.5rem;
            border-radius: 8px;
            font-weight: 600;
            box-shadow: 0 2px 6px rgba(55, 114, 255, 0.3);
            transition: all 0.3s ease;
        }
        
        .stButton > button:hover {
            background: linear-gradient(135deg, #2a5bd9 0%, #1d4cb3 100%);
            transform: translateY(-2px);
            box-shadow: 0 4px 12px rgba(55, 114, 255, 0.4);
        }
        
        /* TABS */
        .stTabs [aria-selected="true"] {
            color: #3772FF !important;
            border-bottom: 2px solid #3772FF !important;
        }
        
        /* PROGRESS BAR */
        .stProgress > div > div > div {
            background: linear-gradient(90deg, #001233, #3772FF);
        }
        
        /* ALERTES PRINCIPALES */
        .stInfo {
            border-left: 4px solid #3772FF !important;
            color: #001233 !important;
        }
        
        .stSuccess {
            border-left: 4px solid #28a745 !important;
            color: #001233 !important;
        }
        
        .stWarning {
            border-left: 4px solid #ffc107 !important;
            color: #001233 !important;
        }
        
        .stError {
            border-left: 4px solid #dc3545 !important;
            color: #001233 !important;
        }
    </style>
    """, unsafe_allow_html=True)