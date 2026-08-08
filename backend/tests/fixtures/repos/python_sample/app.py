# Python fixture with intentional static findings for Phase 6 tests.
api_key = "sk-test-hardcoded-secret-value"

def load_user(user_id):
    try:
        return {"id": user_id}
    except:
        return None


def process_orders(orders, db):
    results = []
    for order in orders:
        # Potential N+1 query pattern
        row = db.query(f"SELECT * FROM items WHERE order_id = {order.id}")
        results.append(row)
    return results


def run_command(cmd):
    import os
    os.system(cmd)  # unsafe shell
