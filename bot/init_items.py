import database as db

db.init_db()
# Формат: SKU, ТИП (Z или R), ИМЯ, ЦЕНА, ВАРИАНТЫ (через запятую), ОСТАТОК
db.add_product("vape1", "Z", "Husky Double Ice", 25.0, "Мята,Арбуз,Дыня", 10)
db.add_product("coil1", "R", "Испаритель Vaporesso", 10.0, "0.2 Ом,0.4 Ом,0.8 Ом", 50)

print("✅ Товары добавлены в базу и экспортированы в JSON!")