import datetime
from typing import Optional, List
from contextlib import asynccontextmanager

import strawberry
from strawberry.fastapi import GraphQLRouter
from fastapi import FastAPI
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, ForeignKey, Enum
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship, Session
import enum


# ============================================================================
# DATABASE SETUP
# ============================================================================

engine = create_engine("sqlite:///ecommerce.db", connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()


# ============================================================================
# ENUMS
# ============================================================================

class OrderStatus(str, enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    SHIPPED = "shipped"
    DELIVERED = "delivered"


# ============================================================================
# DATABASE MODELS
# ============================================================================

class CategoryModel(Base):
    __tablename__ = "categories"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    description = Column(String)
    parent_category_id = Column(Integer, ForeignKey("categories.id"), nullable=True)
    
    parent_category = relationship("CategoryModel", remote_side=[id], backref="subcategories")
    products = relationship("ProductModel", back_populates="category")


class ProductModel(Base):
    __tablename__ = "products"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    description = Column(String)
    price = Column(Float, nullable=False)
    stock_quantity = Column(Integer, nullable=False, default=0)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=False)
    
    category = relationship("CategoryModel", back_populates="products")
    order_items = relationship("OrderItemModel", back_populates="product")


class CustomerModel(Base):
    __tablename__ = "customers"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False)
    address = Column(String)
    registration_date = Column(DateTime, default=datetime.datetime.utcnow)
    
    orders = relationship("OrderModel", back_populates="customer")


class OrderModel(Base):
    __tablename__ = "orders"
    
    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False)
    order_date = Column(DateTime, default=datetime.datetime.utcnow)
    status = Column(Enum(OrderStatus), default=OrderStatus.PENDING)
    total_amount = Column(Float, nullable=False)
    
    customer = relationship("CustomerModel", back_populates="orders")
    items = relationship("OrderItemModel", back_populates="order")


class OrderItemModel(Base):
    __tablename__ = "order_items"
    
    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    quantity = Column(Integer, nullable=False)
    price_at_purchase = Column(Float, nullable=False)
    
    order = relationship("OrderModel", back_populates="items")
    product = relationship("ProductModel", back_populates="order_items")


# ============================================================================
# GRAPHQL TYPES
# ============================================================================

@strawberry.enum
class OrderStatusEnum(enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    SHIPPED = "shipped"
    DELIVERED = "delivered"


@strawberry.type
class Category:
    id: int
    name: str
    description: Optional[str]
    parent_category_id: Optional[int]
    
    @strawberry.field
    def products(self, info) -> List["Product"]:
        db: Session = info.context["db"]
        return db.query(ProductModel).filter(ProductModel.category_id == self.id).all()
    
    @strawberry.field
    def parent_category(self, info) -> Optional["Category"]:
        if self.parent_category_id is None:
            return None
        db: Session = info.context["db"]
        parent = db.query(CategoryModel).filter(CategoryModel.id == self.parent_category_id).first()
        return parent
    
    @strawberry.field
    def subcategories(self, info) -> List["Category"]:
        db: Session = info.context["db"]
        return db.query(CategoryModel).filter(CategoryModel.parent_category_id == self.id).all()


@strawberry.type
class Product:
    id: int
    name: str
    description: Optional[str]
    price: float
    stock_quantity: int
    category_id: int
    
    @strawberry.field
    def category(self, info) -> Category:
        db: Session = info.context["db"]
        return db.query(CategoryModel).filter(CategoryModel.id == self.category_id).first()
    
    @strawberry.field
    def in_stock(self) -> bool:
        return self.stock_quantity > 0


@strawberry.type
class Customer:
    id: int
    name: str
    email: str
    address: Optional[str]
    registration_date: datetime.datetime
    
    @strawberry.field
    def orders(self, info) -> List["Order"]:
        db: Session = info.context["db"]
        return db.query(OrderModel).filter(OrderModel.customer_id == self.id).all()


@strawberry.type
class OrderItem:
    id: int
    order_id: int
    product_id: int
    quantity: int
    price_at_purchase: float
    
    @strawberry.field
    def product(self, info) -> Product:
        db: Session = info.context["db"]
        return db.query(ProductModel).filter(ProductModel.id == self.product_id).first()


@strawberry.type
class Order:
    id: int
    customer_id: int
    order_date: datetime.datetime
    status: OrderStatusEnum
    total_amount: float
    
    @strawberry.field
    def customer(self, info) -> Customer:
        db: Session = info.context["db"]
        return db.query(CustomerModel).filter(CustomerModel.id == self.customer_id).first()
    
    @strawberry.field
    def items(self, info) -> List[OrderItem]:
        db: Session = info.context["db"]
        return db.query(OrderItemModel).filter(OrderItemModel.order_id == self.id).all()


# ============================================================================
# INPUT TYPES
# ============================================================================

@strawberry.input
class CreateProductInput:
    name: str
    description: Optional[str]
    price: float
    stock_quantity: int
    category_id: int


@strawberry.input
class CreateCategoryInput:
    name: str
    description: Optional[str]
    parent_category_id: Optional[int]


@strawberry.input
class CreateCustomerInput:
    name: str
    email: str
    address: Optional[str]


@strawberry.input
class OrderItemInput:
    product_id: int
    quantity: int


@strawberry.input
class CreateOrderInput:
    customer_id: int
    items: List[OrderItemInput]


@strawberry.input
class UpdateOrderStatusInput:
    order_id: int
    status: OrderStatusEnum


# ============================================================================
# RESPONSE TYPES
# ============================================================================

@strawberry.type
class CreateProductResponse:
    product: Product


@strawberry.type
class CreateCategoryResponse:
    category: Category


@strawberry.type
class CreateCustomerResponse:
    customer: Customer


@strawberry.type
class CreateOrderResponse:
    order: Order


@strawberry.type
class UpdateOrderStatusResponse:
    order: Order


# ============================================================================
# QUERIES
# ============================================================================

@strawberry.type
class Query:
    @strawberry.field
    def categories(self, info) -> List[Category]:
        db: Session = info.context["db"]
        return db.query(CategoryModel).all()
    
    @strawberry.field
    def category(self, info, id: int) -> Optional[Category]:
        db: Session = info.context["db"]
        return db.query(CategoryModel).filter(CategoryModel.id == id).first()
    
    @strawberry.field
    def products(self, info) -> List[Product]:
        db: Session = info.context["db"]
        return db.query(ProductModel).all()
    
    @strawberry.field
    def product(self, info, id: int) -> Optional[Product]:
        db: Session = info.context["db"]
        return db.query(ProductModel).filter(ProductModel.id == id).first()
    
    @strawberry.field
    def customers(self, info) -> List[Customer]:
        db: Session = info.context["db"]
        return db.query(CustomerModel).all()
    
    @strawberry.field
    def customer(self, info, id: int) -> Optional[Customer]:
        db: Session = info.context["db"]
        return db.query(CustomerModel).filter(CustomerModel.id == id).first()
    
    @strawberry.field
    def orders(self, info) -> List[Order]:
        db: Session = info.context["db"]
        return db.query(OrderModel).all()
    
    @strawberry.field
    def order(self, info, id: int) -> Optional[Order]:
        db: Session = info.context["db"]
        return db.query(OrderModel).filter(OrderModel.id == id).first()


# ============================================================================
# MUTATIONS
# ============================================================================

@strawberry.type
class Mutation:
    @strawberry.mutation
    def create_category(self, info, input: CreateCategoryInput) -> CreateCategoryResponse:
        db: Session = info.context["db"]
        
        category = CategoryModel(
            name=input.name,
            description=input.description,
            parent_category_id=input.parent_category_id
        )
        db.add(category)
        db.commit()
        db.refresh(category)
        
        return CreateCategoryResponse(category=category)
    
    @strawberry.mutation
    def create_product(self, info, input: CreateProductInput) -> CreateProductResponse:
        db: Session = info.context["db"]
        
        product = ProductModel(
            name=input.name,
            description=input.description,
            price=input.price,
            stock_quantity=input.stock_quantity,
            category_id=input.category_id
        )
        db.add(product)
        db.commit()
        db.refresh(product)
        
        return CreateProductResponse(product=product)
    
    @strawberry.mutation
    def create_customer(self, info, input: CreateCustomerInput) -> CreateCustomerResponse:
        db: Session = info.context["db"]
        
        customer = CustomerModel(
            name=input.name,
            email=input.email,
            address=input.address
        )
        db.add(customer)
        db.commit()
        db.refresh(customer)
        
        return CreateCustomerResponse(customer=customer)
    
    @strawberry.mutation
    def create_order(self, info, input: CreateOrderInput) -> CreateOrderResponse:
        db: Session = info.context["db"]
        
        # Calculate total amount and validate stock
        total_amount = 0.0
        order_items_data = []
        
        for item_input in input.items:
            product = db.query(ProductModel).filter(ProductModel.id == item_input.product_id).first()
            if not product:
                raise Exception(f"Product with id {item_input.product_id} not found")
            
            if product.stock_quantity < item_input.quantity:
                raise Exception(f"Insufficient stock for product {product.name}")
            
            item_total = product.price * item_input.quantity
            total_amount += item_total
            
            order_items_data.append({
                "product_id": product.id,
                "quantity": item_input.quantity,
                "price_at_purchase": product.price
            })
        
        # Create order
        order = OrderModel(
            customer_id=input.customer_id,
            status=OrderStatus.PENDING,
            total_amount=total_amount
        )
        db.add(order)
        db.flush()
        
        # Create order items and update stock
        for item_data in order_items_data:
            order_item = OrderItemModel(
                order_id=order.id,
                product_id=item_data["product_id"],
                quantity=item_data["quantity"],
                price_at_purchase=item_data["price_at_purchase"]
            )
            db.add(order_item)
            
            # Decrease stock quantity
            product = db.query(ProductModel).filter(ProductModel.id == item_data["product_id"]).first()
            product.stock_quantity -= item_data["quantity"]
        
        db.commit()
        db.refresh(order)
        
        return CreateOrderResponse(order=order)
    
    @strawberry.mutation
    def update_order_status(self, info, input: UpdateOrderStatusInput) -> UpdateOrderStatusResponse:
        db: Session = info.context["db"]
        
        order = db.query(OrderModel).filter(OrderModel.id == input.order_id).first()
        if not order:
            raise Exception(f"Order with id {input.order_id} not found")
        
        order.status = OrderStatus(input.status.value)
        db.commit()
        db.refresh(order)
        
        return UpdateOrderStatusResponse(order=order)


# ============================================================================
# DATABASE INITIALIZATION
# ============================================================================

def init_database():
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    
    # Check if data already exists
    if db.query(CategoryModel).first():
        db.close()
        return
    
    # Create sample categories
    electronics = CategoryModel(name="Electronics", description="Electronic devices and accessories")
    db.add(electronics)
    db.flush()
    
    computers = CategoryModel(
        name="Computers", 
        description="Laptops and desktops",
        parent_category_id=electronics.id
    )
    phones = CategoryModel(
        name="Phones", 
        description="Mobile phones and accessories",
        parent_category_id=electronics.id
    )
    db.add_all([computers, phones])
    db.flush()
    
    clothing = CategoryModel(name="Clothing", description="Apparel and fashion")
    db.add(clothing)
    db.flush()
    
    # Create sample products
    laptop = ProductModel(
        name="Laptop Pro",
        description="High performance laptop",
        price=1299.99,
        stock_quantity=50,
        category_id=computers.id
    )
    mouse = ProductModel(
        name="Wireless Mouse",
        description="Ergonomic wireless mouse",
        price=29.99,
        stock_quantity=200,
        category_id=computers.id
    )
    phone = ProductModel(
        name="Smartphone X",
        description="Latest smartphone model",
        price=899.99,
        stock_quantity=100,
        category_id=phones.id
    )
    tshirt = ProductModel(
        name="Cotton T-Shirt",
        description="Comfortable cotton t-shirt",
        price=19.99,
        stock_quantity=0,  # Out of stock
        category_id=clothing.id
    )
    db.add_all([laptop, mouse, phone, tshirt])
    db.flush()
    
    # Create sample customers
    customer1 = CustomerModel(
        name="John Doe",
        email="john@example.com",
        address="123 Main St, City, Country"
    )
    customer2 = CustomerModel(
        name="Jane Smith",
        email="jane@example.com",
        address="456 Oak Ave, Town, Country"
    )
    db.add_all([customer1, customer2])
    db.flush()
    
    # Create sample orders
    order1 = OrderModel(
        customer_id=customer1.id,
        status=OrderStatus.DELIVERED,
        total_amount=1329.98
    )
    db.add(order1)
    db.flush()
    
    order_item1 = OrderItemModel(
        order_id=order1.id,
        product_id=laptop.id,
        quantity=1,
        price_at_purchase=1299.99
    )
    order_item2 = OrderItemModel(
        order_id=order1.id,
        product_id=mouse.id,
        quantity=1,
        price_at_purchase=29.99
    )
    db.add_all([order_item1, order_item2])
    
    db.commit()
    db.close()
    
    print("Database initialized with sample data")


# ============================================================================
# FASTAPI APPLICATION
# ============================================================================

def get_db_context():
    db = SessionLocal()
    try:
        return {"db": db}
    finally:
        pass


async def get_context():
    return get_db_context()


schema = strawberry.Schema(query=Query, mutation=Mutation)
graphql_app = GraphQLRouter(schema, context_getter=get_context)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_database()
    yield


app = FastAPI(
    title="E-Commerce Product Catalog API",
    description="GraphQL API for e-commerce product catalog",
    lifespan=lifespan
)

app.include_router(graphql_app, prefix="/graphql")


@app.get("/")
def root():
    return {
        "message": "E-Commerce Product Catalog API",
        "graphql_endpoint": "/graphql",
        "graphql_playground": "Navigate to /graphql in your browser"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
