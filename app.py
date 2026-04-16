import streamlit as st
import pandas as pd
import os
from datetime import datetime
import imaplib
import smtplib
import email
from email.message import EmailMessage

# --- CONFIGURATION ---
EMAIL = st.secrets["EMAIL_USER"]
PASSWORD = st.secrets["EMAIL_PASS"]
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 465
EXCEL_SUIVI = "suivi_traduction.xlsx"

st.set_page_config(page_title="AdminTrad Platform", layout="wide")

# --- FONCTIONS LOGIQUES ---

def charger_donnees():
    if os.path.exists(EXCEL_SUIVI):
        return pd.read_excel(EXCEL_SUIVI)
    return pd.DataFrame(columns=['Date', 'Client', 'Fichier', 'Statut', 'Email_Client'])

def envoyer_email_traduction(destinataire, nom_fichier, contenu_fichier, nom_original, message_perso):
    """Envoie l'email avec la pièce jointe via SMTP"""
    msg = EmailMessage()
    msg['Subject'] = f"Traduction terminée : {nom_original}"
    msg['From'] = EMAIL
    msg['To'] = destinataire
    msg.set_content(message_perso)

    # Ajout de la pièce jointe
    msg.add_attachment(
        contenu_fichier,
        maintype='application',
        subtype='octet-stream',
        filename=nom_original
    )

    try:
        with smtplib.SMTP_SSL(SMTP_SERVER, SMTP_PORT) as smtp:
            smtp.login(EMAIL, PASSWORD)
            smtp.send_message(msg)
        return True, "E-mail envoyé avec succès !"
    except Exception as e:
        return False, f"Erreur d'envoi : {e}"

# --- INTERFACE UTILISATEUR ---

st.title("🚀 AdminTrad Dashboard")

df = charger_donnees()

# Sidebar pour les stats et infos
with st.sidebar:
    st.header("État du système")
    st.success(f"Connecté : {EMAIL}")
    if st.button("🔄 Rafraîchir la liste"):
        st.rerun()

# Affichage du tableau de bord
st.subheader("📋 Projets en cours")
if not df.empty:
    st.dataframe(df, use_container_width=True, hide_index=True)
    
    st.markdown("---")
    
    # Formulaire d'envoi
    st.subheader("📤 Finaliser et Envoyer une traduction")
    
    projets_en_cours = df[df['Statut'] == 'En cours']
    
    if not projets_en_cours.empty:
        with st.form("form_envoi"):
            col1, col2 = st.columns(2)
            
            with col1:
                choix = st.selectbox("Sélectionner le projet", projets_en_cours['Fichier'].tolist())
                f_info = projets_en_cours[projets_en_cours['Fichier'] == choix].iloc[0]
                destinataire = f_info['Email_Client']
                st.text(f"Destinataire : {destinataire}")
            
            with col2:
                fichier_upload = st.file_uploader("Joindre la traduction", type=['pdf', 'docx', 'txt', 'zip'])
            
            message_perso = st.text_area("Message pour le client", 
                                        f"Bonjour,\n\nVeuillez trouver ci-joint votre traduction terminée pour le fichier : {choix}.\n\nCordialement,\nL'équipe AdminTrad.")
            
            submit = st.form_submit_button("Envoyer au client")
            
            if submit:
                if fichier_upload is not None:
                    with st.spinner("Envoi de l'e-mail..."):
                        success, error_msg = envoyer_email_traduction(
                            destinataire, 
                            choix, 
                            fichier_upload.read(), 
                            fichier_upload.name,
                            message_perso
                        )
                        
                        if success:
                            # Mise à jour de l'Excel
                            df.loc[df['Fichier'] == choix, 'Statut'] = 'Terminé'
                            df.to_excel(EXCEL_SUIVI, index=False)
                            st.success(f"✅ Terminé ! Le client {destinataire} a reçu sa traduction.")
                            st.balloons()
                        else:
                            st.error(error_msg)
                else:
                    st.warning("⚠️ Veuillez uploader un fichier avant d'envoyer.")
    else:
        st.info("Tout est à jour ! Aucun projet en attente.")
else:
    st.info("Aucune donnée trouvée dans le fichier Excel.")