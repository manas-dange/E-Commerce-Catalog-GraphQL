# E-Commerce Product Catalog API

A complete GraphQL API for an e-commerce platform built with FastAPI, Strawberry GraphQL, and SQLite.

## 🎯 Project Overview

This is a **fully functional e-commerce GraphQL API** with all essential features:
- **FastAPI** - Modern Python web framework
- **Strawberry GraphQL** - Type-safe GraphQL library for Python
- **SQLAlchemy** - ORM for database operations
- **SQLite** - Lightweight embedded database

## 📦 Database Models

All 5 required models with complete relationships:

1. **Category** - Self-referential for parent/child subcategories
2. **Product** - Belongs to a category, tracks stock
3. **Customer** - Has multiple orders, order history
4. **Order** - Tracks status (pending → processing → shipped → delivered) and total amount
5. **OrderItem** - Junction table linking orders and products with price at purchase time

## 🚀 Installation & Setup

### 1. Create a virtual environment (recommended):
```bash
python3 -m venv venv
source venv/bin/activate  # On macOS/Linux
```

### 2. Install dependencies:
```bash
pip install -r requirements.txt
```

### 3. Run the application:
```bash
python3 app.py
```

### 4. Verify server is running:
```bash
lsof -i :8000  # Should show python3 process
```

**Access Points:**
- API: `http://localhost:8000`
- GraphQL Playground: `http://localhost:8000/graphql`

## 📊 Sample Data

The database is automatically initialized on first run with:

**Categories:**
- Electronics (parent)
  - Computers (subcategory)
  - Phones (subcategory)
- Clothing (parent)

**Products:**
- Laptop Pro ($1,299.99, stock: 50) - in Computers
- Wireless Mouse ($29.99, stock: 200) - in Computers
- Smartphone X ($899.99, stock: 100) - in Phones
- Cotton T-Shirt ($19.99, stock: 0 - OUT OF STOCK) - in Clothing

**Customers:**
- John Doe (john@example.com) - has 1 existing order
- Jane Smith (jane@example.com)

**Orders:**
- Order #1 for John Doe (Status: DELIVERED, Total: $1,329.98)

---

## 🧪 Complete Test Suite

### TEST 1: Browse All Products with Categories

**Purpose:** Verify all products are returned with category relationships and stock tracking

```graphql
query GetAllProducts {
  products {
    id
    name
    description
    price
    stockQuantity
    inStock
    category {
      id
      name
    }
  }
}
```

**Expected Result:**
- ✅ Returns 4 products (Laptop Pro, Wireless Mouse, Smartphone X, Cotton T-Shirt)
- ✅ T-Shirt shows `inStock: false` (stock = 0)
- ✅ Each product shows its category relationship
- ✅ `inStock` is a computed field based on `stockQuantity`

---

### TEST 2: Categories with Parent-Child Hierarchy

**Purpose:** Verify self-referential category structure works correctly

```graphql
query GetCategoriesHierarchy {
  categories {
    id
    name
    description
    parentCategoryId
    parentCategory {
      name
    }
    subcategories {
      id
      name
    }
    products {
      name
      price
    }
  }
}
```

**Expected Result:**
- ✅ Electronics shows 2 subcategories: Computers, Phones
- ✅ Computers shows `parentCategory: "Electronics"`
- ✅ Each category lists its products
- ✅ Self-referential relationship working correctly

---

### TEST 3: Customer Order History

**Purpose:** Verify customer can view complete order history with items and pricing

```graphql
query GetCustomerOrders {
  customer(id: 1) {
    id
    name
    email
    address
    registrationDate
    orders {
      id
      orderDate
      status
      totalAmount
      items {
        quantity
        priceAtPurchase
        product {
          name
          price
        }
      }
    }
  }
}
```

**Expected Result:**
- ✅ Shows John Doe's details and registration date
- ✅ Shows order with status DELIVERED
- ✅ Total amount: $1,329.98
- ✅ Items: 1× Laptop Pro + 1× Wireless Mouse
- ✅ `priceAtPurchase` vs current `price` comparison visible

---

### TEST 4: Create a New Product ✏️

**Purpose:** Verify product creation with category assignment

```graphql
mutation CreateNewProduct {
  createProduct(input: {
    name: "Gaming Keyboard"
    description: "RGB mechanical keyboard with Cherry MX switches"
    price: 149.99
    stockQuantity: 75
    categoryId: 2
  }) {
    product {
      id
      name
      price
      stockQuantity
      category {
        name
      }
    }
  }
}
```

**Expected Result:**
- ✅ New product created with auto-generated ID (5)
- ✅ Assigned to category: Computers
- ✅ Stock quantity: 75 units
- ✅ All fields saved correctly

---

### TEST 5: Place an Order (Stock Decreases!) 🛒

**Purpose:** Verify order creation, total calculation, and automatic stock decrease

**Step 1 - Check stock before order:**
```graphql
query CheckStockBefore {
  product(id: 1) {
    name
    stockQuantity
  }
  product(id: 2) {
    name
    stockQuantity
  }
}
```

**Expected:** Laptop: 50, Mouse: 200

**Step 2 - Place order:**
```graphql
mutation PlaceOrder {
  createOrder(input: {
    customerId: 1
    items: [
      { productId: 1, quantity: 2 }
      { productId: 2, quantity: 3 }
    ]
  }) {
    order {
      id
      orderDate
      status
      totalAmount
      items {
        product {
          name
        }
        quantity
        priceAtPurchase
      }
    }
  }
}
```

**Expected Result:**
- ✅ Total automatically calculated: $2,689.95 (2 × $1,299.99 + 3 × $29.99)
- ✅ Status set to PENDING
- ✅ Order date auto-generated
- ✅ Price captured at time of purchase

**Step 3 - Verify stock decreased:**
```graphql
query CheckStockAfter {
  product(id: 1) {
    name
    stockQuantity
  }
  product(id: 2) {
    name
    stockQuantity
  }
}
```

**Expected Result:**
- ✅ Laptop stock: 50 → 48 (decreased by 2)
- ✅ Mouse stock: 200 → 197 (decreased by 3)
- ✅ **Stock management is automatic!**

---

### TEST 6: Try Ordering Out-of-Stock Product ❌

**Purpose:** Verify stock validation prevents ordering unavailable items

```graphql
mutation OrderOutOfStock {
  createOrder(input: {
    customerId: 1
    items: [
      { productId: 4, quantity: 1 }
    ]
  }) {
    order {
      id
    }
  }
}
```

**Expected Result:**
- ❌ Error returned: "Insufficient stock for product Cotton T-Shirt"
- ✅ Order is NOT created
- ✅ Stock validation working correctly

---

### TEST 7: Update Order Status 📦

**Purpose:** Verify order status can be updated through workflow

```graphql
mutation UpdateStatus {
  updateOrderStatus(input: {
    orderId: 2
    status: SHIPPED
  }) {
    order {
      id
      status
      orderDate
      totalAmount
    }
  }
}
```

**Expected Result:**
- ✅ Order status changed from PENDING → SHIPPED
- ✅ Status workflow: PENDING → PROCESSING → SHIPPED → DELIVERED

---

### TEST 8: Create New Customer 👤

**Purpose:** Verify customer creation with auto-generated registration date

```graphql
mutation CreateCustomer {
  createCustomer(input: {
    name: "Alice Johnson"
    email: "alice@example.com"
    address: "789 Pine Street, Village"
  }) {
    customer {
      id
      name
      email
      registrationDate
    }
  }
}
```

**Expected Result:**
- ✅ New customer created with auto-generated ID (3)
- ✅ Registration date automatically set to current timestamp
- ✅ Email uniqueness enforced (try creating duplicate)

---

### TEST 9: View All Orders 📊

**Purpose:** Verify complete order listing with relationships

```graphql
query GetAllOrders {
  orders {
    id
    orderDate
    status
    totalAmount
    customer {
      name
      email
    }
    items {
      quantity
      priceAtPurchase
      product {
        name
      }
    }
  }
}
```

**Expected Result:**
- ✅ All orders in system displayed
- ✅ Each order shows customer details
- ✅ Each order shows all items with products
- ✅ Nested GraphQL relationships working

---

### TEST 10: Create Category with Subcategory

**Purpose:** Verify self-referential category creation

```graphql
mutation CreateCategory {
  createCategory(input: {
    name: "Accessories"
    description: "Tech accessories and peripherals"
    parentCategoryId: 1
  }) {
    category {
      id
      name
      parentCategoryId
      parentCategory {
        name
      }
    }
  }
}
```

**Expected Result:**
- ✅ New subcategory created under Electronics
- ✅ Parent-child relationship established
- ✅ Can nest categories multiple levels deep

---

## 📋 Additional Query Examples


### Get specific product by ID
```graphql
query GetProduct {
  product(id: 1) {
    id
    name
    description
    price
    stockQuantity
    inStock
    category {
      name
      parentCategory {
        name
      }
    }
  }
}
```

### Get specific category with all relationships
```graphql
query GetCategory {
  category(id: 1) {
    id
    name
    description
    parentCategoryId
    subcategories {
      id
      name
      products {
        name
        stockQuantity
      }
    }
    products {
      id
      name
      price
      inStock
    }
  }
}
```

### Get specific order with full details
```graphql
query GetOrder {
  order(id: 1) {
    id
    orderDate
    status
    totalAmount
    customer {
      name
      email
      address
    }
    items {
      quantity
      priceAtPurchase
      product {
        name
        description
        price
        category {
          name
        }
      }
    }
  }
}
```

### Get all customers
```graphql
query GetAllCustomers {
  customers {
    id
    name
    email
    registrationDate
    orders {
      id
      totalAmount
      status
    }
  }
}
```

---

## 🎯 Key Features Demonstrated

### ✅ Database Models & Relationships
- **Self-referential categories** - Parent/child hierarchy with unlimited nesting
- **Many-to-many through junction table** - Orders ↔ Products via OrderItem
- **One-to-many relationships** - Category → Products, Customer → Orders
- **Foreign key constraints** - Data integrity enforced

### ✅ Business Logic
- **Automatic stock management** - Stock decreases when orders are placed
- **Price history tracking** - Captures product price at time of purchase
- **Total calculation** - Order total automatically calculated from items
- **Stock validation** - Prevents ordering products with insufficient stock
- **Order status workflow** - Track orders through lifecycle (PENDING → PROCESSING → SHIPPED → DELIVERED)

### ✅ GraphQL Features
- **Nested queries** - Traverse relationships: Product → Category → Parent Category
- **Computed fields** - `inStock` derived from `stockQuantity`
- **Input types** - Clean, type-safe mutation interfaces
- **Response types** - Structured, predictable mutation responses
- **Filters** - Query specific entities by ID

### ✅ Data Integrity
- **Foreign key relationships** - Enforced at database level
- **Stock quantity validation** - Business rule enforcement
- **Unique constraints** - Email uniqueness for customers
- **Proper error handling** - Clear error messages returned

---

## 🏗️ Architecture Highlights

### Single File Design
- **All code in `app.py`** - Easy to understand and deploy
- **Clear sections** - Models, Types, Queries, Mutations clearly separated
- **Clean code** - No clever tricks, straightforward Python
- **Well-commented** - Section headers for easy navigation

### Database Design
- **SQLite** - Zero-configuration, file-based database
- **SQLAlchemy ORM** - Pythonic database operations
- **Auto-initialization** - Sample data created on first run
- **Persistent storage** - Data saved in `ecommerce.db` file

### GraphQL Schema
- **Strawberry decorators** - Type-safe schema definition
- **FastAPI integration** - Modern async Python framework
- **GraphQL playground** - Built-in interactive documentation
- **Context management** - Database sessions properly handled

---

## 🔧 Development Tips

### Reset Database
To start fresh with new sample data:
```bash
rm ecommerce.db
python3 app.py  # Will recreate with sample data
```

### Check if Server is Running
```bash
lsof -i :8000  # Shows process using port 8000
```

### Stop Server
```bash
# In terminal where server is running
Ctrl+C

# Or kill by process ID
kill -9 <PID>
```

### View SQLite Database
```bash
sqlite3 ecommerce.db
.tables
.schema categories
SELECT * FROM products;
.quit
```

---

## 📝 API Endpoints

| Endpoint | Description |
|----------|-------------|
| `GET /` | API information and health check |
| `POST /graphql` | GraphQL API endpoint |
| `GET /graphql` | GraphQL Playground (interactive UI) |

---

## 🎓 Learning Points

1. **Self-referential relationships** - Categories can reference themselves for hierarchies
2. **Junction tables** - OrderItem enables many-to-many with extra data (quantity, price)
3. **Price history** - Always store transaction prices separately from current prices
4. **Computed fields** - Derive values dynamically in GraphQL types
5. **Transaction handling** - Stock updates in same transaction as order creation
6. **Nested GraphQL queries** - Traverse relationships in single query
7. **Input validation** - Check business rules before persisting data

---

## ✅ Requirements Checklist

### Database Models
- ✅ Category (with self-referential parent_category_id)
- ✅ Product (with category_id foreign key)
- ✅ Customer (with registration_date)
- ✅ Order (with status enum and total_amount)
- ✅ OrderItem (junction table with price_at_purchase)

### Features
- ✅ Browse products and categories
- ✅ View category hierarchies (parent/subcategories)
- ✅ Place orders with multiple items
- ✅ Automatic stock quantity management
- ✅ Order history for customers
- ✅ Track price at time of purchase
- ✅ Order status workflow
- ✅ Stock validation

### Test Cases
- ✅ Products query returns all products with category
- ✅ Categories with subcategories show parent-child relationship
- ✅ Order creation decreases product stock quantity
- ✅ Order total is calculated correctly from items
- ✅ Customer can view their order history
- ✅ Products with zero stock show out of stock
- ✅ Stock validation prevents invalid orders

---

## 🚀 Production Considerations

For production deployment, consider:

1. **Database**: Migrate from SQLite to PostgreSQL/MySQL
2. **Authentication**: Add JWT/OAuth for customer authentication
3. **Pagination**: Implement cursor-based pagination for large datasets
4. **Rate limiting**: Protect API from abuse
5. **Error logging**: Add structured logging (e.g., Sentry)
6. **CORS**: Configure allowed origins
7. **Environment variables**: Use `.env` for configuration
8. **Docker**: Containerize for consistent deployment
9. **Testing**: Add unit tests and integration tests
10. **Monitoring**: Add metrics and health checks

---

## 📄 License

This project is provided as-is for educational purposes.

---

## 🤝 Contributing

This is a demonstration project. Feel free to fork and extend with additional features:
- Shopping cart management
- Product search and filtering
- Reviews and ratings
- Payment integration
- Shipping calculations
- Discount codes
- Inventory alerts

---

**Built with ❤️ using FastAPI, Strawberry GraphQL, and SQLAlchemy**
