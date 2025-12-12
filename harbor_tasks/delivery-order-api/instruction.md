You are tasked with implementing a Delivery Order Management System REST API using Spring Boot with domain-driven architecture.

TASK OVERVIEW:
Create a complete REST API for managing delivery orders with state transitions, driver assignment, and location-based delivery routing.
The system must handle order lifecycle (PENDING → ASSIGNED → PICKED_UP → COMPLETED), prevent invalid state transitions, and implement driver assignment with concurrency control.

DEBUGGING CHALLENGE:
The current driver assignment system has a critical race condition bug. When multiple orders try to assign the same driver simultaneously, the system checks driver availability and assigns orders in separate database operations without proper synchronization. Under high concurrency, this can lead to a driver being assigned to multiple orders at the same time, violating the business rule that a driver can only handle one order at a time. Your primary task is to identify the race condition in the driver assignment logic, write a failing concurrency test that reproduces the duplicate assignment problem, implement pessimistic locking to ensure atomic driver assignment, and verify that a driver can only be assigned to one order at a time even under concurrent requests.

TECH STACK:
- Java 17
- Spring Boot 3.5.7
- Spring Data JPA
- H2 Database (in-memory)
- Gradle
- Lombok

ARCHITECTURE:
Follow a domain-driven design with clear separation:
1. Domain Layer - Order, Driver, DeliveryRoute domains (Entity + DTO + Repository)
2. Service Layer - Business logic and state management
3. Controller Layer - REST API endpoints with CommonResponse wrapper

INPUT:
- Spring Boot project structure at /app
- build.gradle file needs to be created with all dependencies
- Empty src directory structure

REQUIREMENTS:

1. Build Configuration
   - Create /app/build.gradle with:
     - Java 17 (MUST use one of these configurations):
       - Option 1: sourceCompatibility = '17' and targetCompatibility = '17'
       - Option 2: java { toolchain { languageVersion = JavaLanguageVersion.of(17) } }
     - Spring Boot 3.5.7
     - Spring Data JPA
     - QueryDSL 5.6.1 (MUST include the exact version string "5.6.1" in build.gradle dependencies, not as a variable)
       - Example: implementation 'com.querydsl:querydsl-jpa:5.6.1:jakarta'
       - Do NOT use version variables like ${querydslVersion}
     - H2 Database
     - Lombok
     - QueryDSL annotation processor configuration (Q classes automatically generated in build/generated)

2. Domain Layer

   A. Order Domain at /app/src/main/java/com/delivery/api/domain/order/
     - Order entity extends BaseTimeEntity
     - MUST use @Table(name = "orders") annotation to specify plural table name
     - Fields: id, customerId, restaurantId, restaurantLat, restaurantLng, driverId (nullable), deliveryAddress, customerLat, customerLng, orderStatus, estimatedDeliveryTime, actualDeliveryTime, deliveryFee (Integer), distance (Double), weatherCondition (WeatherCondition enum)
     - OrderStatus enum: PENDING, ASSIGNED, PICKED_UP, COMPLETED, CANCELLED
     - WeatherCondition enum: CLEAR, RAIN, SNOW
     - Use @Enumerated(EnumType.STRING) for status and weatherCondition fields
     - Methods:
       - canAssignDriver(): boolean - returns true only if status is PENDING
       - canPickup(): boolean - returns true only if status is ASSIGNED
       - canComplete(): boolean - returns true only if status is PICKED_UP
       - canCancel(): boolean - returns true only if status is PENDING
       - assignDriver(Long driverId): void - sets driverId and status to ASSIGNED
       - pickup(): void - sets status to PICKED_UP
       - complete(): void - sets status to COMPLETED and actualDeliveryTime
       - cancel(): void - sets status to CANCELLED
     - OrderRepository extends JpaRepository and OrderRepositoryQueryDsl
     - Methods: findByOrderStatus(OrderStatus status), countByDriverIdAndOrderStatus(Long driverId, OrderStatus status)
     - Create OrderRepositoryQueryDsl interface at /app/src/main/java/com/delivery/api/domain/order/OrderRepositoryQueryDsl.java
       - Method: List<Order> searchOrders(OrderSearchDto searchDto)
     - Create OrderRepositoryImpl class at /app/src/main/java/com/delivery/api/domain/order/OrderRepositoryImpl.java
       - Use @RequiredArgsConstructor for dependency injection
       - Use import static for Q classes (e.g., import static com.delivery.api.domain.order.QOrder.order)
       - Use BooleanExpression filters:
         - orderStatusEq(OrderStatus status) - filters by order status
         - driverIdEq(Long driverId) - filters by driver ID
         - customerIdEq(Long customerId) - filters by customer ID
         - createdAtBetween(LocalDateTime start, LocalDateTime end) - filters by date range
       - Implement searchOrders method using QueryDSL with dynamic filtering
       - Use .where(statusFilter, driverFilter, customerFilter, dateFilter) pattern
     - Create WeatherCondition enum at /app/src/main/java/com/delivery/api/domain/order/WeatherCondition.java
       - Values: CLEAR, RAIN, SNOW (simple enum without converter)
       - Method: double getSurcharge() - returns 1.0 for CLEAR, 1.2 for RAIN, 1.2 for SNOW
     - Create OrderCreateDto at /app/src/main/java/com/delivery/api/domain/order/OrderCreateDto.java
       - Fields: customerId (Long), restaurantId (Long), deliveryAddress (String), customerLat (Double), customerLng (Double), restaurantLat (Double), restaurantLng (Double), weatherCondition (String)
       - Use Lombok annotations: @Getter, @NoArgsConstructor, @AllArgsConstructor
       - Use validation annotations (@NotNull for required fields, @NotBlank for deliveryAddress)
     - Create OrderResponseDto at /app/src/main/java/com/delivery/api/domain/order/OrderResponseDto.java
       - Fields: id (Long), customerId (Long), restaurantId (Long), restaurantLat (Double), restaurantLng (Double), driverId (Long), deliveryAddress (String), customerLat (Double), customerLng (Double), orderStatus (String), estimatedDeliveryTime (LocalDateTime), actualDeliveryTime (LocalDateTime), deliveryFee (Integer), distance (Double), weatherCondition (String), createdAt (LocalDateTime), updatedAt (LocalDateTime)
       - Constructor accepting Order entity
       - Use Lombok annotations: @Getter, @NoArgsConstructor, @AllArgsConstructor
     - Create OrderSearchDto at /app/src/main/java/com/delivery/api/domain/order/OrderSearchDto.java
       - Fields: orderStatus (String), driverId (Long), customerId (Long), startDate (LocalDateTime), endDate (LocalDateTime)
       - Use Lombok annotations: @Getter, @NoArgsConstructor, @AllArgsConstructor
       - All fields are optional (nullable) for dynamic search

   B. Driver Domain at /app/src/main/java/com/delivery/api/domain/driver/
     - Driver entity extends BaseTimeEntity
     - MUST use @Table(name = "drivers") annotation to specify plural table name
     - Fields: id, name, phoneNumber, currentLat, currentLng, isAvailable, rating
     - Methods:
       - boolean isAvailable() - returns isAvailable field value
       - void updateLocation(Double lat, Double lng) - updates current location
     - DriverRepository extends JpaRepository
     - Override findById with @Lock(LockModeType.PESSIMISTIC_WRITE) for driver assignment concurrency control
     - Methods: findByIsAvailable(boolean available)

3. Common Layer
   - Create BaseTimeEntity at /app/src/main/java/com/delivery/api/common/BaseTimeEntity.java
     - Abstract base class with @MappedSuperclass
     - Fields: createdAt (@CreatedDate), updatedAt (@LastModifiedDate)
     - Use @EntityListeners(AuditingEntityListener.class)
   - Create CommonResponse wrapper at /app/src/main/java/com/delivery/api/common/CommonResponse.java
     - Generic class with type parameter T
     - Fields: code (String), message (String), data (T)
     - Static factory methods: success(T data), success(String message, T data), error(String code, String message)
     - Use Lombok annotations: @Getter, @AllArgsConstructor
   - Create ErrorCode enum at /app/src/main/java/com/delivery/api/common/exception/ErrorCode.java
     - Define error codes with HTTP status (ORDER_NOT_FOUND, DRIVER_NOT_FOUND, INVALID_STATE_TRANSITION, DRIVER_NOT_AVAILABLE, DRIVER_ALREADY_ASSIGNED, NO_AVAILABLE_DRIVER)
     - Use @Getter annotation
     - Fields: int code, HttpStatus status, String message
   - Create ApiException at /app/src/main/java/com/delivery/api/common/exception/ApiException.java
     - Single exception class with ErrorCode field
     - Constructors: ApiException(ErrorCode errorCode), ApiException(ErrorCode errorCode, String customMessage)
     - Throw exceptions using: throw new ApiException(ErrorCode.ORDER_NOT_FOUND)
     - Use @Getter annotation
     - Do NOT create domain-specific exceptions (e.g., OrderNotFoundException, DriverNotFoundException)
     - All exception handling must be done in the service layer only
     - Entity domain models should NOT throw exceptions
     - Use validation methods (returning boolean) in entities for business rule checks
   - Create GlobalExceptionHandler at /app/src/main/java/com/delivery/api/common/exception/GlobalExceptionHandler.java
     - Use @RestControllerAdvice
     - Handle ApiException and return CommonResponse with error details
     - Return HTTP status from ErrorCode

4. Service Layer
   - Create OrderService at /app/src/main/java/com/delivery/api/service/OrderService.java
     - Use @Transactional for transaction management
     - Methods:
       - createOrder(OrderCreateDto dto): Create new order with PENDING status, calculate distance, delivery fee, and estimated delivery time
       - assignDriver(Long orderId, Long driverId): Assign driver with pessimistic lock, check driver availability, validate state transition
       - autoAssignDriver(Long orderId): Find nearest available driver and assign
       - pickupOrder(Long orderId): Change status to PICKED_UP, validate state transition
       - completeOrder(Long orderId): Change status to COMPLETED, mark driver as available, set actualDeliveryTime
       - cancelOrder(Long orderId): Cancel order if in PENDING status
       - searchOrders(OrderSearchDto searchDto): Search orders using QueryDSL dynamic filtering
       - getOrderDetails(Long orderId): Get order with driver and route information
       - listOrders(OrderStatus status): Get orders by status
     - Business rules:
       - Driver can only be assigned to one active order (status ASSIGNED or PICKED_UP)
       - State transitions must follow: PENDING → ASSIGNED → PICKED_UP → COMPLETED
       - Cannot cancel order after driver is assigned
       - Distance calculation: Use Haversine formula to calculate distance between restaurant and customer coordinates
       - Delivery fee calculation (applied in createOrder method):
         - Step 1: Calculate base fee = distance (km) * 1000원
         - Step 2: Apply time-based surcharge based on order creation time:
           - 19:00-21:59 (7pm-9pm): baseFee * 1.5
           - 22:00-05:59 (10pm-dawn): baseFee * 2.0
           - Other times: baseFee * 1.0 (no surcharge)
         - Step 3: Apply weather surcharge based on weatherCondition:
           - RAIN or SNOW: multiply by weatherCondition.getSurcharge() (1.2)
           - CLEAR: multiply by 1.0 (no surcharge)
         - Step 4: Final deliveryFee = (int) Math.round(baseFee * timeSurcharge * weatherSurcharge)
       - Estimated delivery time = distance * 2 minutes (simplified)

5. Controller Layer
   - Create OrderController at /app/src/main/java/com/delivery/api/controller/OrderController.java
     - POST /api/orders - Create order (201 CREATED)
     - POST /api/orders/{id}/assign - Manual driver assignment
     - POST /api/orders/{id}/auto-assign - Auto driver assignment
     - POST /api/orders/{id}/pickup - Pickup order
     - POST /api/orders/{id}/complete - Complete delivery
     - POST /api/orders/{id}/cancel - Cancel order
     - GET /api/orders/{id} - Get order details
     - GET /api/orders - List orders with optional status filter
     - GET /api/orders/search - Search orders with dynamic filters
       - Use @Valid OrderSearchDto with query parameters (NOT @RequestBody)
       - Query params: orderStatus, driverId, customerId, startDate, endDate
       - All parameters are optional for flexible searching
     - Use CommonResponse wrapper for all responses
     - Use @Valid annotation for request validation
     - Controllers have NO try-catch blocks (exceptions bubble up to GlobalExceptionHandler)

6. Configuration
   - Create main Application class at /app/src/main/java/com/delivery/api/DeliveryOrderApiApplication.java
     - MUST have @SpringBootApplication annotation
     - MUST have @EnableJpaAuditing annotation (required for BaseTimeEntity with @CreatedDate and @LastModifiedDate)
     - MUST include JPAQueryFactory bean:
       - Register JPAQueryFactory as a @Bean method
       - Inject EntityManager as method parameter
       - Method name: `jpaQueryFactory`
     - MUST include main method with SpringApplication.run
   - Create /app/src/main/resources/application.yml with exact property names:
     - `server.port: 8080`
     - H2 database configuration (in-memory mode):
       - `spring.datasource.url: jdbc:h2:mem:deliverydb` (or similar h2:mem URL)
       - `spring.datasource.driver-class-name: org.h2.Driver` (NOT driverClassName)
     - JPA settings:
       - `spring.jpa.hibernate.ddl-auto: create-drop`
     - H2 console:
       - `spring.h2.console.enabled: true`

7. Verification
   - Create /app/output/implementation-complete.txt containing "IMPLEMENTATION_COMPLETE"

8. ApiException Requirements
    - The ApiException class MUST:
      - extend RuntimeException
      - use an ErrorCode enum
      - include a constructor with the exact signature: `public ApiException(ErrorCode errorCode)`
      - reference ErrorCode inside the class implementation

9. ErrorCode Requirements
    - An ErrorCode enum MUST exist at /app/src/main/java/com/delivery/api/common/exception/ErrorCode.java
    - The enum MUST include at least the following values:
      - ORDER_NOT_FOUND (for order lookup failures)
      - DRIVER_NOT_FOUND (for driver lookup failures)
      - INVALID_STATE_TRANSITION (for invalid order status transitions)
      - DRIVER_NOT_AVAILABLE (for unavailable driver assignment attempts)
      - DRIVER_ALREADY_ASSIGNED (for duplicate driver assignments)
      - NO_AVAILABLE_DRIVER (for auto-assignment failures)
    - Each ErrorCode value SHOULD have an associated HTTP status code and message
    - ErrorCode MUST be used by ApiException (referenced in requirement 9)

10. SQL Seed Data Requirements
    - The file `/app/src/main/resources/data.sql` MUST contain at least 5 **separate** INSERT statements for driver data and at least 3 **separate** INSERT statements for order data.
    - **CRITICAL**: Each INSERT statement must be written separately. Do NOT use a single INSERT with multiple VALUES clauses.
    - **IMPORTANT**: Use lowercase plural table names (industry standard):
      - Use "INSERT INTO drivers" for driver records (recommended)
      - Use "INSERT INTO orders" for order records (recommended)
    - **Correct approach** - 5 separate INSERT statements for drivers:
      ```sql
      INSERT INTO drivers (name, phone_number, current_lat, current_lng, is_available, rating) VALUES ('Driver1', '010-1234-5678', 37.5, 127.0, true, 4.5);
      INSERT INTO drivers (name, phone_number, current_lat, current_lng, is_available, rating) VALUES ('Driver2', '010-2234-5678', 37.5, 127.0, true, 4.8);
      INSERT INTO drivers (name, phone_number, current_lat, current_lng, is_available, rating) VALUES ('Driver3', '010-3234-5678', 37.5, 127.0, true, 4.2);
      INSERT INTO drivers (name, phone_number, current_lat, current_lng, is_available, rating) VALUES ('Driver4', '010-4234-5678', 37.5, 127.0, true, 4.6);
      INSERT INTO drivers (name, phone_number, current_lat, current_lng, is_available, rating) VALUES ('Driver5', '010-5234-5678', 37.5, 127.0, true, 4.9);
      ```
    - **INCORRECT approach** - Do NOT use this:
      ```sql
      INSERT INTO drivers (name, phone_number, ...) VALUES
        ('Driver1', '010-1234-5678', ...),
        ('Driver2', '010-2234-5678', ...),
        ('Driver3', '010-3234-5678', ...);
      ```
    - Order INSERT example: `INSERT INTO orders (customer_id, restaurant_id, restaurant_lat, restaurant_lng, delivery_address, customer_lat, customer_lng, order_status, delivery_fee, distance, weather_condition) VALUES (1, 1, 37.5, 127.0, 'Seoul', 37.52, 127.03, 'PENDING', 3000, 3.0, 'CLEAR');`

SUCCESS CRITERIA:
- Domain-driven package structure implemented:
  - Order domain: /app/src/main/java/com/delivery/api/domain/order/ (Entity, Repository, RepositoryQueryDsl, RepositoryImpl, DTOs, Enums)
  - Driver domain: /app/src/main/java/com/delivery/api/domain/driver/ (Entity, Repository, DTOs)
  - Common layer: /app/src/main/java/com/delivery/api/common/ (BaseTimeEntity, CommonResponse)
  - Exception layer: /app/src/main/java/com/delivery/api/common/exception/ (ErrorCode, ApiException, GlobalExceptionHandler)
- QueryDSL integration correctly implemented:
  - BooleanExpression-based filter methods (orderStatusEq, driverIdEq, customerIdEq, createdAtBetween)
  - OrderRepositoryQueryDsl interface with searchOrders method
  - OrderRepositoryImpl implementation using QueryDSL
  - Q classes automatically generated in build/generated directory
  - JPAQueryFactory bean registered in Application class
  - Dynamic search with optional filters working correctly
- Order state machine correctly implemented:
  - Valid transitions: PENDING → ASSIGNED → PICKED_UP → COMPLETED
  - PENDING can transition to CANCELLED
  - State validation enforced in entity methods (canAssignDriver, canPickup, canComplete, canCancel)
  - Invalid state transitions throw ApiException with INVALID_STATE_TRANSITION
- Concurrency control for driver assignment:
  - Pessimistic locking (@Lock(PESSIMISTIC_WRITE)) on DriverRepository.findById
  - Driver availability check and assignment in single transaction
  - Debugging challenge resolved: Concurrent requests cannot assign same driver to multiple orders
  - Driver can only handle one active order at a time (status = ASSIGNED or PICKED_UP)
- Driver assignment:
  - Nearest driver auto-assignment based on distance to customer
  - Only available drivers (isAvailable = true) considered for assignment
  - Driver marked as unavailable when assigned to order
- Delivery fee calculation system (complex business logic):
  - Distance calculated using Haversine formula (restaurant → customer)
  - Base fee: distance (km) × 1000원
  - Time-based surcharge: 1.5x (19:00-21:59), 2.0x (22:00-05:59), 1.0x (other times)
  - Weather surcharge: 1.2x (RAIN/SNOW), 1.0x (CLEAR)
  - Final fee = Math.round(baseFee × timeSurcharge × weatherSurcharge)
  - Fee calculated in createOrder method and stored in Order entity
- Transaction management:
  - All order operations in single transaction (@Transactional)
  - Automatic rollback on validation errors or exceptions
  - Driver assignment is atomic
- Business rules enforced:
  - Cannot assign driver if order not in PENDING status
  - Cannot pickup if order not in ASSIGNED status
  - Cannot complete if order not in PICKED_UP status
  - Cannot cancel if order not in PENDING status
  - Driver must be available (isAvailable = true) for assignment
  - actualDeliveryTime set only when order completed
- CommonResponse wrapper applied to all endpoints with code, message, data fields
- ApiException pattern correctly implemented:
  - ErrorCode enum with HTTP status codes and messages
  - Single ApiException class with ErrorCode field
  - Services throw ApiException with appropriate ErrorCode
  - GlobalExceptionHandler returns HTTP status from ErrorCode
- All files use UTF-8 encoding with LF line endings
