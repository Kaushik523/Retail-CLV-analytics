# Recommended DAX Measures: Retail CLV Analytics

This file contains copy-pasteable DAX formulas for the required metrics in your Power BI report.

---

## 1. Core Transaction Measures

### Total Revenue
Calculates the net revenue (sales minus returns) from the fact table.
```dax
Total Revenue = SUM(fact_transactions[Revenue])
```

### Total Orders
Counts the unique transactions (Invoices).
```dax
Total Orders = DISTINCTCOUNT(fact_transactions[InvoiceNo])
```

### Total Quantity Sold
Calculates the total quantity of items sold.
```dax
Total Quantity Sold = SUM(fact_transactions[Quantity])
```

---

## 2. Customer & Activity Measures

### Total Customers
Counts unique customers in the transaction record.
```dax
Total Customers = DISTINCTCOUNT(fact_transactions[CustomerKey])
```

### Average Order Value (AOV)
Average spend per order transaction.
```dax
Average Order Value = 
DIVIDE(
    [Total Revenue], 
    [Total Orders], 
    0
)
```

### Revenue per Customer
Average spend per customer.
```dax
Revenue per Customer = 
DIVIDE(
    [Total Revenue], 
    [Total Customers], 
    0
)
```

### Repeat Customer Rate
Percentage of customers with more than one order.
```dax
Repeat Customer Rate = 
VAR CustomerWithMultipleOrders = 
    CALCULATE(
        COUNTROWS(dim_customers),
        dim_customers[Frequency] > 0
    )
VAR ActiveCustomers = COUNTROWS(dim_customers)
RETURN
    DIVIDE(CustomerWithMultipleOrders, ActiveCustomers, 0)
```

---

## 3. Predictive CLV Measures

### Predicted CLV
Sum of predicted customer lifetime value for the future 100 days.
```dax
Predicted CLV = SUM(dim_customers[Predicted_CLV])
```

### High-Value Customers Count
Count of customers classified in the "High Value" CLV category.
```dax
High-Value Customers Count = 
CALCULATE(
    COUNTROWS(dim_customers),
    dim_customers[CLV_Category] = "High Value"
)
```

### At-Risk High-Value Customers Count
Count of high-value customers who are currently classified as "At Risk" (long inactive but historically frequent).
```dax
At-Risk High-Value Customers Count = 
CALCULATE(
    COUNTROWS(dim_customers),
    dim_customers[Segment] = "At Risk",
    dim_customers[CLV_Category] = "High Value"
)
```

### Average Predicted CLV
Average future expected value per customer.
```dax
Average Predicted CLV = AVERAGE(dim_customers[Predicted_CLV])
```
