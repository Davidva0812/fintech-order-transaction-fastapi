from fastapi import FastAPI, HTTPException, status, Depends
import aiosqlite
from app.database import DB_FILE, lifespan
from app.schemas import OrderCreateInput, OrderResponse
from decimal import Decimal

app = FastAPI(title="FinTech Order & Transaction System (SQLite)",
              lifespan=lifespan)


async def get_db():
    async with aiosqlite.connect(DB_FILE) as db:
        db.row_factory = aiosqlite.Row  # Így név alapján is elérjük az oszlopokat
        yield db


@app.post("/api/orders", response_model=OrderResponse,
          status_code=status.HTTP_201_CREATED)
async def create_order(order_data: OrderCreateInput,
                       db: aiosqlite.Connection = Depends(get_db)):
    try:
        # ELINDÍTJUK A TRANZAKCIÓT (BEGIN)
        await db.execute("BEGIN TRANSACTION")

        # 1. Felhasználó ellenőrzése
        async with db.execute("SELECT 1 FROM users WHERE id = ?",
                              (order_data.user_id,)) as cursor:
            user_exists = await cursor.fetchone()
        if not user_exists:
            raise HTTPException(status_code=404,
                                detail=f"User with ID {order_data.user_id} not found")

        total_amount = Decimal("0.00")
        items_to_process = []

        # 2. Tételek, árak és raktárkészlet ellenőrzése
        for item in order_data.items:
            async with db.execute(
                    "SELECT price, stock_quantity FROM products WHERE id = ?",
                    (item.product_id,)) as cursor:
                product = await cursor.fetchone()

            if not product:
                raise HTTPException(status_code=404,
                                    detail=f"Product with ID {item.product_id} not found")

            if product['stock_quantity'] < item.quantity:
                raise HTTPException(
                    status_code=400,
                    detail=f"Insufficient stock for product ID {item.product_id}. Available: {product['stock_quantity']}"
                )

            item_total = Decimal(str(product['price'])) * item.quantity
            total_amount += item_total

            items_to_process.append({
                "product_id": item.product_id,
                "quantity": item.quantity,
                "price_at_purchase": product['price'],
                "new_stock": product['stock_quantity'] - item.quantity
            })

        # 3. Rendelés beszúrása
        cursor = await db.execute(
            "INSERT INTO orders (user_id, status, total_amount) VALUES (?, 'pending', ?)",
            (order_data.user_id, float(total_amount))
        )
        order_id = cursor.lastrowid  # SQLite-ban így kérjük el a friss ID-t

        # 4. Tételek mentése és raktárkészlet frissítése
        for item in items_to_process:
            await db.execute(
                "INSERT INTO order_items (order_id, product_id, quantity, price_at_purchase) VALUES (?, ?, ?, ?)",
                (order_id, item["product_id"], item["quantity"],
                 float(item["price_at_purchase"]))
            )
            await db.execute(
                "UPDATE products SET stock_quantity = ? WHERE id = ?",
                (item["new_stock"], item["product_id"])
            )

        # 5. Tranzakció (fizetés) rögzítése
        await db.execute(
            "INSERT INTO transactions (order_id, payment_method, status) VALUES (?, ?, 'success')",
            (order_id, order_data.payment_method)
        )

        # 6. Rendelés lezárása
        await db.execute("UPDATE orders SET status = 'completed' WHERE id = ?",
                         (order_id,))

        # Ha minden sikerült, véglegesítjük (COMMIT)
        await db.commit()

        return OrderResponse(
            order_id=order_id,
            status="completed",
            total_amount=total_amount,
            message="Order placed safely using SQLite Transaction!"
        )

    except HTTPException:
        await db.rollback()
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500,
                            detail=f"Database error: {str(e)}")