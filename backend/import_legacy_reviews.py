"""
Script pentru importarea recenziilor din vechea bază de date în noua structură
"""
import asyncio
import aiomysql
import uuid
from datetime import datetime
import re
import sys
sys.path.append('/app/backend')
from config import DB_CONFIG

async def import_legacy_reviews():
    """
    Importă recenziile din fișierul SQL vechi în noua structură a bazei de date
    """
    
    # Citim fișierul SQL
    with open('/tmp/imported_reviews.sql', 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Extragem toate INSERT-urile (valorile sunt separate prin virgulă pe aceeași linie)
    # Pattern pentru fiecare tuplu de valori
    value_pattern = r"\((\d+),'([^']*?)',(\d+),'((?:[^']|'')*?)','((?:[^']|'')*?)',(\d+),'([^']+?)'\)"
    
    matches = re.findall(value_pattern, content, re.DOTALL)
    
    print(f"🔍 Găsite {len(matches)} recenzii în fișierul SQL")
    
    if not matches:
        print("❌ Nu am găsit recenzii în format așteptat")
        return
    
    # Conectare la baza de date
    pool = await aiomysql.create_pool(**DB_CONFIG)
    
    imported_count = 0
    skipped_count = 0
    
    try:
        async with pool.acquire() as conn:
            async with conn.cursor() as cur:
                for match in matches:
                    old_id, username, rating, description, product, team_member_id, created_at = match
                    
                    # Adaptăm datele la noua structură
                    product_title = product.strip() if product.strip() and product.strip() != '0' else 'Recenzie Kirby'
                    # Limităm titlul la 200 caractere pentru a evita erori
                    if len(product_title) > 200:
                        product_title = product_title[:197] + '...'
                    
                    new_review = {
                        'id': str(uuid.uuid4()),
                        'client_name': username.strip()[:200],  # Limitare și pentru nume
                        'review_title': product_title,
                        'review_text': description.strip(),
                        'rating': int(rating),
                        'review_type': 'presentation',  # Toate sunt de tip prezentare
                        'date': created_at,
                        'approved': True  # Aprobăm automat recenziile importate
                    }
                    
                    # Validări
                    if not new_review['client_name'] or not new_review['review_text']:
                        print(f"⚠️  Omitem recenzia {old_id} - lipsește nume sau text")
                        skipped_count += 1
                        continue
                    
                    if len(new_review['review_text']) < 3:
                        print(f"⚠️  Omitem recenzia {old_id} - text prea scurt")
                        skipped_count += 1
                        continue
                    
                    # Verificăm dacă există deja o recenzie similară (evităm duplicate)
                    await cur.execute(
                        "SELECT id FROM reviews WHERE client_name = %s AND review_text = %s LIMIT 1",
                        (new_review['client_name'], new_review['review_text'])
                    )
                    existing = await cur.fetchone()
                    
                    if existing:
                        print(f"⏭️  Omitem recenzia duplicat: {new_review['client_name'][:30]}...")
                        skipped_count += 1
                        continue
                    
                    # Inserăm în noua structură
                    await cur.execute(
                        """
                        INSERT INTO reviews (id, client_name, review_title, review_text, rating, review_type, date, approved)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                        """,
                        (
                            new_review['id'],
                            new_review['client_name'],
                            new_review['review_title'],
                            new_review['review_text'],
                            new_review['rating'],
                            new_review['review_type'],
                            new_review['date'],
                            new_review['approved']
                        )
                    )
                    
                    imported_count += 1
                    
                    if imported_count % 50 == 0:
                        print(f"✅ Import în progres: {imported_count} recenzii...")
                
                await conn.commit()
                
                # Statistici finale
                await cur.execute("SELECT COUNT(*) FROM reviews")
                total = await cur.fetchone()
                
                print("\n" + "="*60)
                print(f"✅ IMPORT FINALIZAT CU SUCCES!")
                print("="*60)
                print(f"📊 Recenzii importate: {imported_count}")
                print(f"⏭️  Recenzii omise (duplicate/invalide): {skipped_count}")
                print(f"📈 Total recenzii în baza de date: {total[0]}")
                print("="*60)
                
    finally:
        pool.close()
        await pool.wait_closed()

if __name__ == "__main__":
    asyncio.run(import_legacy_reviews())
