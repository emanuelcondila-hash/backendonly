#!/bin/bash

# Script de import recenzii din baza veche
# Rulează cu: ./import_reviews.sh

echo "🔄 Import Recenzii din Baza Veche"
echo "=================================="
echo ""

# Verifică dacă MySQL este disponibil
if ! command -v mysql &> /dev/null; then
    echo "❌ MySQL nu este instalat!"
    exit 1
fi

# Citește credențialele din .env
if [ -f .env ]; then
    export $(grep -v '^#' .env | xargs)
else
    echo "❌ Fișierul .env nu există!"
    exit 1
fi

# Verifică conexiunea MySQL
echo "📡 Testez conexiunea la baza de date..."
mysql -h ${MYSQL_HOST:-localhost} -u ${MYSQL_USER:-root} -p${MYSQL_PASSWORD} -e "USE ${MYSQL_DB};" 2>/dev/null

if [ $? -ne 0 ]; then
    echo "❌ Nu mă pot conecta la MySQL!"
    echo "   Verifică credentials în .env"
    exit 1
fi

echo "✅ Conexiune MySQL OK"
echo ""

# Verifică câte recenzii există deja
CURRENT_COUNT=$(mysql -h ${MYSQL_HOST:-localhost} -u ${MYSQL_USER:-root} -p${MYSQL_PASSWORD} ${MYSQL_DB} -sN -e "SELECT COUNT(*) FROM reviews;")
echo "📊 Recenzii curente în baza de date: $CURRENT_COUNT"
echo ""

# Confirmă import
read -p "Vrei să continui cu importul? (y/n) " -n 1 -r
echo ""
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "Import anulat."
    exit 0
fi

# Import reviews
echo "📥 Import recenzii..."
mysql -h ${MYSQL_HOST:-localhost} -u ${MYSQL_USER:-root} -p${MYSQL_PASSWORD} ${MYSQL_DB} < reviews_import.sql

if [ $? -eq 0 ]; then
    NEW_COUNT=$(mysql -h ${MYSQL_HOST:-localhost} -u ${MYSQL_USER:-root} -p${MYSQL_PASSWORD} ${MYSQL_DB} -sN -e "SELECT COUNT(*) FROM reviews;")
    IMPORTED=$((NEW_COUNT - CURRENT_COUNT))
    
    echo ""
    echo "✅ Import finalizat cu succes!"
    echo "   Recenzii înainte: $CURRENT_COUNT"
    echo "   Recenzii acum: $NEW_COUNT"
    echo "   Importate: $IMPORTED"
else
    echo "❌ Eroare la import!"
    exit 1
fi

echo ""
echo "🎉 Gata! Recenziile au fost importate în baza nouă!"
