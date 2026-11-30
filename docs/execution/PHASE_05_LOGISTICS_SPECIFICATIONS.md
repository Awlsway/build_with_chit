# Phase 5 Logistics Specifications

## Source
Extracted from: `D:\LAN2\.reference_temp\metrics-lmis.ts`  
(Copy of `D:\LAN\server\metrics-lmis.ts`)  
Extraction Date: 26 November 2026

---

## Overview

The LMIS (Logistics Management Information System) metrics engine processes transactions from three core tables to calculate stock balances, consumption patterns, and generate alerts for low stock and expiring items.

**Core Architecture:**
- Transaction replay in chronological order
- Lot-level tracking (ItemID = unique lot identifier)
- Item-level aggregation (DesID = item description)
- Category-level aggregation (EID = essential item category)
- Dual-store model: Main Store and Sub Store

---

## 1. Transaction Replay Logic

### 1.1 Receive Transactions

**Table:** `5Receive`

**Key Fields:**
- `DesID` / `ItemID`: Item description ID and unique lot identifier
- `Quantity` / `Qty`: Amount received
- `RDate` / `rdate`: Receive date
- `LotNo` / `lotNo`: Lot number (string)
- `ExDate` / `exDate`: Expiry date
- `FormNo`: Form number for tracking
- `Remark` / `remark`: Additional notes

**Processing Logic (Lines 93-118):**
```
For each receive transaction:
  1. Extract DesID and ItemID
  2. Create ItemID → DesID mapping (for later resolution)
  3. Add quantity to item.totalReceived
  4. Add quantity to item.mainStoreSoh (opening balance in main store)
  5. Create lot balance record:
     - mainStoreSoh = qty
     - subStoreSoh = 0
     - lotNo, exDate, remark stored for reference
```

**Key Insight:** Receive transactions establish the ItemID → DesID mapping that is essential for processing Issue and Consumption transactions, which only contain ItemID.

### 1.2 Issue Transactions

**Table:** `6Issue`

**Key Fields:**
- `ItemID` / `itemID`: Unique lot identifier (links to 5Receive)
- `Quantity` / `Qty`: Amount issued
- `IssDate` / `issDate`: Issue date
- `IssTo` / `issTo`: Destination store code
- `IssFormNo`: Form number for tracking

**Processing Logic (Lines 130-158):**
```
For each issue transaction:
  1. Resolve DesID from ItemID via 5Receive lookup
  2. Add quantity to item.totalIssued
  3. Subtract quantity from item.mainStoreSoh
  4. Subtract quantity from lot-level mainStoreSoh balance
  5. If IssTo = 5 (Sub Store destination):
     - Add quantity to item.subStoreSoh
     - Add quantity to lot-level subStoreSoh balance
     - Mark ItemID as "issued to sub store" (for consumption processing)
```

**Store Codes:**
- `IssTo = 5` or `IssTo = "5"`: Sub Store (triggers sub store accounting)
- Other values: External issue (not tracked in sub store)

**Critical Rule:** Only lots with `IssTo = 5` can have consumption deducted from sub store.

### 1.3 Consumption Transactions

**Table:** `7Consumption`

**Key Fields:**
- `ItemID` / `itemID`: Unique lot identifier (links to 5Receive)
- `ConQty` / `Quantity`: Amount consumed
- `ConDate` / `Date`: Consumption date
- `FormNo`: Form number for tracking
- `Location`: Location code

**Processing Logic (Lines 161-181):**
```
For each consumption transaction:
  1. Resolve DesID from ItemID via 5Receive lookup
  2. Add quantity to item.totalConsumed
  3. If this ItemID was issued to sub store (IssTo = 5):
     - Subtract quantity from item.subStoreSoh
     - Subtract quantity from lot-level subStoreSoh balance
  4. Otherwise:
     - Consumption recorded but no stock deduction (external consumption)
```

**Critical Rule:** Consumption only deducts from sub store if that specific lot (ItemID) was previously issued to sub store via IssTo = 5.

### 1.4 Lot Tracking

**Lot Balance Structure (Lines 82-90):**
```typescript
interface LotBalance {
  mainStoreSoh: number;    // Current balance in main store
  subStoreSoh: number;     // Current balance in sub store
  lotNo: string;           // Lot number identifier
  exDate: string;          // Formatted expiry date
  rawExDate: Date | null;  // Raw Date object for calculations
  remark: string;          // Additional notes
}
```

**Lot Population (Lines 184-203):**
- Only lots with positive combined balance are included by default
- `includeNegativeLots = true` includes negative balances (for diagnostics)
- Lot quantity = mainStoreSoh + subStoreSoh
- Each lot retains separate main/sub store balances for transparency

### 1.5 Store Management

**Main Store:**
- Initial destination for all Receive transactions
- Source for all Issue transactions
- Tracks items not yet issued to sub store

**Sub Store:**
- Receives items via Issue transactions with IssTo = 5
- Source for Consumption transactions (if lot was issued to sub store)
- Typically the clinical/dispensing area

**Combined SOH:**
```
combinedSoh = item.mainStoreSoh + item.subStoreSoh
```

---

## 2. Consumption Calculations

### 2.1 Average Monthly Consumption

**Formula (Line 217):**
```javascript
averageConsumption = Math.round((totalConsumed / periodMonths) * 10) / 10
```

**Parameters:**
- `totalConsumed`: Sum of all consumption transactions for the item
- `periodMonths`: Fixed value of **6** (representing 6-month window)

**Rounding:**
- Multiply by 10, round, divide by 10
- Result: **one decimal place** (e.g., 123.4)

**Zero Consumption Handling:**
```javascript
averageConsumption = totalConsumed > 0 ? Math.round((totalConsumed / 6) * 10) / 10 : 0
```
- If `totalConsumed = 0`: returns **0.0**
- No special handling for negative values (should not occur)

### 2.2 Period Definition

**6-Month Window:**
- Hardcoded as `periodMonths = 6` (Line 216)
- Represents the lookback period for calculating average consumption
- All consumption transactions in the dataset are included (no date filtering)

**Assumption:** The source data covers exactly the desired 6-month period.

### 2.3 Consumption at Essential Level

**Same formula applied (Lines 297, 661):**
```javascript
ess.averageConsumption = ess.totalConsumed > 0 
  ? Math.round((ess.totalConsumed / 6) * 10) / 10 
  : 0
```

**Aggregation:**
- Sum `totalConsumed` across all items within essential category
- Apply same 6-month average formula
- One decimal place rounding

---

## 3. MOS (Months of Stock) Calculations

### 3.1 MOS Formula

**Item-Level MOS (Line 218):**
```javascript
mos = averageConsumption > 0 
  ? Math.round((combinedSoh / averageConsumption) * 10) / 10 
  : 0
```

**Essential-Level MOS (Lines 298, 662):**
```javascript
ess.mos = ess.averageConsumption > 0 
  ? Math.round((combinedSoh / ess.averageConsumption) * 10) / 10 
  : 0
```

**Components:**
- `combinedSoh`: mainStoreSoh + subStoreSoh (current combined stock)
- `averageConsumption`: Monthly average over 6 months
- **Rounding:** One decimal place (multiply by 10, round, divide by 10)

### 3.2 Zero Average Handling

**Rule:**
```javascript
if (averageConsumption > 0) {
  mos = round(combinedSoh / averageConsumption, 1)
} else {
  mos = 0
}
```

**Interpretation:**
- When `averageConsumption = 0`: **MOS = 0**
- Prevents division by zero
- Zero MOS triggers critical alert if stock exists

**Edge Cases:**
- Zero stock, zero consumption: MOS = 0 (no alert if `combinedSoh = 0`)
- Positive stock, zero consumption: MOS = 0 (triggers critical alert)
- Zero stock, positive consumption: MOS = 0 (triggers critical alert)

### 3.3 Stock Status Thresholds

**Critical Stock (Lines 220-227, 299-300, 663-664):**
```
MOS < 1.0 → Status: "Low Stock" / "Critical stockout risk"
```
- Less than 1 month of supply remaining
- Immediate action required

**Reorder Warning (Lines 228-236, 301-302, 665-666):**
```
MOS >= 1.0 AND MOS < 2.0 → Status: "Reorder Warning" / "Reorder needed"
```
- Between 1 and 2 months of supply
- Procurement should be initiated

**Optimal (Lines 304, 668):**
```
MOS >= 2.0 → Status: "Optimal"
```
- At least 2 months of supply
- No immediate action required

---

## 4. SOH (Stock on Hand) Calculations

### 4.1 Current Stock Formula

**Combined SOH:**
```
combinedSoh = mainStoreSoh + subStoreSoh
```

**Main Store SOH:**
```
mainStoreSoh = opening_balance + total_received - total_issued
```

**Sub Store SOH:**
```
subStoreSoh = total_issued_to_substore - total_consumed_from_substore
```

### 4.2 Transaction Impact

**Receive (Lines 102-104):**
```javascript
item.totalReceived += qty;
item.mainStoreSoh += qty;
```

**Issue (Lines 137-154):**
```javascript
item.totalIssued += qty;
item.mainStoreSoh -= qty;

if (issTo === 5) {
  item.subStoreSoh += qty;
}
```

**Consumption (Lines 167-178):**
```javascript
item.totalConsumed += qty;

if (subStoreItemIds.has(itemID)) {
  item.subStoreSoh -= qty;
}
```

### 4.3 Lot-Level Aggregation

**Lot Balance Tracking (Lines 184-203):**
```javascript
itemIdBalances.forEach((bal, itemID) => {
  const remainingQty = bal.mainStoreSoh + bal.subStoreSoh;
  
  if (remainingQty > 0 || includeNegativeLots) {
    item.lots.push({
      lotNo: bal.lotNo,
      exDate: bal.exDate,
      quantity: remainingQty,
      mainStoreSoh: bal.mainStoreSoh,
      subStoreSoh: bal.subStoreSoh,
      remark: bal.remark
    });
  }
});
```

**Aggregation Rules:**
- Each ItemID (unique lot) maintains separate balance
- Lots with zero or negative balance excluded by default
- Item-level SOH = sum of all lot balances for that DesID

### 4.4 Item-Level Aggregation

**From Lots to Items (Lines 278-290):**
```javascript
itemsSummaryList.forEach((item) => {
  const ess = essentialSummaryMap.get(item.eid);
  if (ess) {
    ess.totalReceived += item.totalReceived;
    ess.totalIssued += item.totalIssued;
    ess.totalConsumed += item.totalConsumed;
    ess.mainStoreSoh += item.mainStoreSoh;
    ess.subStoreSoh += item.subStoreSoh;
  }
});
```

---

## 5. Expiry Management

### 5.1 Expiry Window Definition

**Six-Month Window (Line 208):**
```javascript
const sixMonthsLimit = new Date(
  referenceDate.getFullYear(),
  referenceDate.getMonth() + 7,
  0,
  23, 59, 59, 999
);
```

**Calculation Logic:**
- Start: `referenceDate` (default: current date, or parameter `expiryReferenceDate`)
- End: Last moment of the 6th month from reference
- Example: Reference = Jan 15, 2026 → Limit = Jul 31, 2026 23:59:59.999

**Month Offset Logic:**
- `getMonth() + 7`: 7 months from reference
- Day `0`: Last day of previous month (= end of 6th month)

### 5.2 Expiry Severity Levels

**Expired (Lines 240-252):**
```javascript
isExpired = (lot.rawExDate <= referenceDate)
severity = "critical"
message = `Expired on ${lot.exDate} (Lot: ${lot.lotNo})`
```

**High Risk (Lines 240-254):**
```javascript
monthsLeft <= 3
severity = "high"
message = `Expiry warning! Expiring soon on ${exDate} (~${monthsLeft} months left...)`
```

**Medium Risk (Lines 240-256):**
```javascript
isWithinSixMonths = (lot.rawExDate <= sixMonthsLimit)
monthsLeft > 3
severity = "medium"
message = `Expiry warning! Expiring soon on ${exDate} (~${monthsLeft} months left...)`
```

### 5.3 Months Remaining Calculation

**Formula (Line 244):**
```javascript
const monthsLeft = Math.round(
  (lot.rawExDate.getTime() - referenceDate.getTime()) / (1000 * 60 * 60 * 24 * 30.5)
);
```

**Components:**
- Milliseconds difference: `rawExDate.getTime() - referenceDate.getTime()`
- Convert to days: `/ (1000 * 60 * 60 * 24)`
- Convert to months: `/ 30.5` (average month length)
- Round to nearest integer

### 5.4 Alert Generation for Expiry

**Trigger Condition (Lines 238-258):**
```javascript
if (lot.rawExDate && isWithinSixMonths) {
  alerts.push({
    type: "EXPIRY",
    item: item.description,
    lotNo: lot.lotNo,
    exDate: lot.exDate,
    lotBalance: lot.quantity,
    message: /* severity-dependent message */,
    severity: isExpired ? "critical" : (monthsLeft <= 3 ? "high" : "medium")
  });
}
```

**Rules:**
- Alert generated only if lot has expiry date (`rawExDate` exists)
- Alert generated only if expiry is within 6-month window
- Severity determined by time remaining

---

## 6. Alert Generation

### 6.1 Low Stock Alerts

**Critical Stockout (Lines 220-227):**
```javascript
if (item.mos < 1.0) {
  alerts.push({
    type: "LOW_STOCK",
    item: item.description,
    essentialName: item.essentialName,
    message: `Critical stockout risk! Combined stock (${combinedSoh}) covers only ${item.mos} months of supply.`,
    value: combinedSoh
  });
}
```

**Reorder Warning (Lines 228-236):**
```javascript
else if (item.mos < 2.0) {
  alerts.push({
    type: "LOW_STOCK",
    item: item.description,
    essentialName: item.essentialName,
    message: `Reorder needed! Combined stock (${combinedSoh}) covers ${item.mos} months of supply.`,
    value: combinedSoh
  });
}
```

**Trigger Logic:**
- Generated per item (DesID level)
- Based on MOS calculation
- Includes current stock level and MOS value in message

### 6.2 Expiry Alerts

**Alert Structure (Lines 245-256):**
```javascript
alerts.push({
  type: "EXPIRY",
  item: item.description,
  lotNo: lot.lotNo,
  exDate: lot.exDate,
  lotBalance: lot.quantity,
  message: /* message string */,
  severity: "critical" | "high" | "medium"
});
```

**Generation Per Lot:**
- Each lot within 6-month window generates separate alert
- Multiple alerts possible per item (different lots)
- Sorted by severity: critical > high > medium

### 6.3 Alert Thresholds Summary

| Alert Type | Condition | Severity | Action Required |
|------------|-----------|----------|-----------------|
| LOW_STOCK | MOS < 1.0 | Critical | Immediate procurement |
| LOW_STOCK | 1.0 ≤ MOS < 2.0 | Warning | Initiate reorder |
| EXPIRY | Expired (≤ today) | Critical | Dispose/return |
| EXPIRY | ≤ 3 months | High | Prioritize usage |
| EXPIRY | 3-6 months | Medium | Monitor |

---

## 7. Item/Lot Mappings

### 7.1 ItemID/DesID Resolution

**Primary Mapping (Lines 78-99):**
```javascript
const itemIdToDesId = new Map<number, number>();

receives.forEach((r) => {
  const desID = getDesID(r);
  const itemID = getItemID(r);
  if (desID !== undefined && itemID !== undefined) {
    itemIdToDesId.set(itemID, desID);
  }
});
```

**Resolution Function (Lines 121-127):**
```javascript
const resolveDesId = (row: any): number | undefined => {
  const itemID = getItemID(row);
  if (itemID !== undefined && itemIdToDesId.has(itemID)) {
    return itemIdToDesId.get(itemID);
  }
  return undefined;
};
```

**Key Insight:**
- `5Receive` is the ONLY source of ItemID → DesID mapping
- `6Issue` and `7Consumption` only contain ItemID
- Resolution is mandatory for processing Issue and Consumption

### 7.2 Lot Alias Handling

**ItemID Concept:**
- ItemID = Unique lot identifier (primary key in 5Receive)
- Different lots of same item have different ItemIDs
- ItemID links transactions across all three tables

**DesID Concept:**
- DesID = Item description identifier (links to 2Description)
- Multiple lots (ItemIDs) can have same DesID
- Used for item-level aggregation

### 7.3 Essential Table Usage

**Essential Lookup (Lines 46-49):**
```javascript
const essentialsMap = new Map();
essentials.forEach((e: any) => {
  essentialsMap.set(
    Number(e.EID),
    e["Essential Name"] || e.EssentialName || "Unknown Category"
  );
});
```

**Description to Essential Mapping (Lines 52-59):**
```javascript
const descriptionsMap = new Map();
descriptions.forEach((d: any) => {
  descriptionsMap.set(Number(d.DesID), {
    desID: Number(d.DesID),
    description: d.Description,
    eid: Number(d.EID),
    essentialName: essentialsMap.get(Number(d.EID)) || "Unknown Category"
  });
});
```

**Table Relationships:**
```
Essential (EID) ← 2Description (EID, DesID) ← 5Receive (DesID, ItemID)
                                               ↓
                                     6Issue (ItemID)
                                     7Consumption (ItemID)
```

### 7.4 Unknown Category Handling

**Filtering (Lines 294, 478-481, 658):**
```javascript
essentialsSummaryList = essentialsList.filter(
  (ess: any) => ess.essentialName !== "Unknown Category"
);

if (category === "Unknown Category") {
  return; // Exclude from trends
}
```

**Purpose:**
- Items without valid EID → "Unknown Category"
- Excluded from essential-level aggregations
- Excluded from consumption trends
- Prevents skewing of category statistics

---

## 8. Helper Functions

### 8.1 Field Accessor Helpers

**getDesID (Lines 11-21):**
```javascript
const getDesID = (row: any): number | undefined => {
  if (row.DesID !== undefined) return Number(row.DesID);
  if (row.DesId !== undefined) return Number(row.DesId);
  if (row.desID !== undefined) return Number(row.desID);
  if (row.desId !== undefined) return Number(row.desId);
  if (row.ItemID !== undefined) return Number(row.ItemID);
  if (row.ItemId !== undefined) return Number(row.ItemId);
  if (row.itemID !== undefined) return Number(row.itemID);
  if (row.itemid !== undefined) return Number(row.itemid);
  return undefined;
};
```

**Purpose:** Handle case variations and field name aliases in source data.

**getItemID (Lines 23-29):**
```javascript
const getItemID = (row: any): number | undefined => {
  if (row.itemID !== undefined) return Number(row.itemID);
  if (row.ItemID !== undefined) return Number(row.ItemID);
  if (row.ItemId !== undefined) return Number(row.ItemId);
  if (row.itemid !== undefined) return Number(row.itemid);
  return undefined;
};
```

**getQuantity (Lines 31-34):**
```javascript
const getQuantity = (row: any): number => {
  const val = row.Quantity ?? row.quantity ?? row.Qty ?? row.qty ?? 0;
  return Number(val);
};
```

**getConQty (Lines 36-39):**
```javascript
const getConQty = (row: any): number => {
  const val = row.ConQty ?? row.conQty ?? row.Conqty ?? row.conqty 
              ?? row.Quantity ?? row.quantity ?? 0;
  return Number(val);
};
```

**getIssTo (Lines 41-43):**
```javascript
const getIssTo = (row: any): string | number | undefined => {
  return row.IssTo ?? row.issTo ?? row.Issto ?? row.isstotal 
         ?? row.IssToCode ?? undefined;
};
```

### 8.2 Date Parsing Helpers

**Receive Date (Lines 323, 603):**
```javascript
const rawDate = r.RDate || r.rdate || r.Rdate;
const date = new Date(rawDate);
if (!isNaN(date.getTime())) { /* use date */ }
```

**Issue Date (Lines 342, 620):**
```javascript
const rawDate = i.IssDate || i.issDate || i.Issdate;
```

**Consumption Date (Lines 360, 586):**
```javascript
const rawDate = c.ConDate || c.condate || c.Condate || c.Date || c.date;
```

**Expiry Date (Line 111):**
```javascript
exDate: r.ExDate ? new Date(r.ExDate).toLocaleDateString() 
                 : (r.exDate ? new Date(r.exDate).toLocaleDateString() 
                             : "No Expiry")
```

### 8.3 Rounding Functions

**One Decimal Place Rounding:**
```javascript
Math.round(value * 10) / 10
```

**Applied to:**
- Average consumption (Lines 217, 297, 661)
- MOS calculations (Lines 218, 298, 662)

**Purpose:** Consistent precision across all metrics.

### 8.4 Aggregation Helpers

**getCategorySoh (Lines 434-446):**
```javascript
const getCategorySoh = (targetEssentialName: string) => {
  let soh = 0;
  runningLotBalances.forEach((bal, itemID) => {
    const desID = itemIdToDesId.get(itemID);
    if (desID !== undefined) {
      const itemInfo = descriptionsMap.get(desID);
      if (itemInfo && itemInfo.essentialName === targetEssentialName) {
        soh += (bal.mainStoreSoh + bal.subStoreSoh);
      }
    }
  });
  return soh;
};
```

**Purpose:** Calculate total SOH for an essential category during timeline replay.

**resolveDesId (Lines 121-127):**
```javascript
const resolveDesId = (row: any): number | undefined => {
  const itemID = getItemID(row);
  if (itemID !== undefined && itemIdToDesId.has(itemID)) {
    return itemIdToDesId.get(itemID);
  }
  return undefined;
};
```

**Purpose:** Map ItemID from Issue/Consumption tables back to DesID.

---

## 9. Consumption Trends Timeline

### 9.1 Timeline Replay Logic

**Event Collection (Lines 308-376):**
```javascript
interface TimelineEvent {
  date: Date;
  type: 'RECEIVE' | 'ISSUE' | 'CONSUMPTION';
  desID: number;
  itemID: number;
  qty: number;
  issTo?: string | number;
}

events.sort((a, b) => a.date.getTime() - b.date.getTime());
```

**Purpose:** Process transactions in chronological order to calculate running balances.

### 9.2 Monthly Aggregation

**Month Identification (Lines 379-396):**
```javascript
const monthDates = new Map<string, { year: number; month: number; sortKey: number }>();

events.forEach(e => {
  if (e.type === 'CONSUMPTION') {
    const monthKey = e.date.toLocaleDateString("en-US", { year: "numeric", month: "short" });
    if (!monthDates.has(monthKey)) {
      monthDates.set(monthKey, {
        year: e.date.getFullYear(),
        month: e.date.getMonth(),
        sortKey: e.date.getFullYear() * 12 + e.date.getMonth()
      });
    }
  }
});
```

**Trend Structure (Lines 399-423):**
```javascript
trendsMap.set(monthKey, {
  month: monthKey,
  sortKey: m.sortKey,
  consumption: {
    total: 0,
    categories: {} // Per essential category
  },
  balance: {
    total: 0,
    categories: {} // Per essential category
  }
});
```

### 9.3 Running Balance Calculation

**Lot Balance Tracking (Lines 426-431, 484-510):**
```javascript
interface RunningLotBal {
  mainStoreSoh: number;
  subStoreSoh: number;
  isIssuedToSubStore: boolean;
}

// During replay:
if (e.type === 'RECEIVE') {
  lot.mainStoreSoh += e.qty;
} else if (e.type === 'ISSUE') {
  lot.mainStoreSoh -= e.qty;
  if (issTo === 5) {
    lot.subStoreSoh += e.qty;
    lot.isIssuedToSubStore = true;
  }
} else if (e.type === 'CONSUMPTION') {
  if (lot.isIssuedToSubStore) {
    lot.subStoreSoh -= e.qty;
  }
  // Record monthly consumption
}
```

**End-of-Month Balance Capture (Lines 449-474, 512-530):**
```javascript
while (currentMonthIdx < sortedMonths.length) {
  const endOfMonthDate = new Date(m.year, m.month + 1, 0, 23, 59, 59, 999);
  
  if (e.date > endOfMonthDate) {
    // Capture balance at end of month
    essentials.forEach((essEntry: any) => {
      const catSoh = getCategorySoh(essEntry.name);
      trend.balance.categories[essEntry.name] = catSoh;
    });
    currentMonthIdx++;
  }
}
```

---

## 10. Transaction History

### 10.1 Recent Transactions List

**Compilation (Lines 534-582):**
```javascript
const recentTransactions: LmisTransaction[] = [];

// Collect from all three tables
receives.forEach(...);  // Type: "RECEIVE"
issues.forEach(...);    // Type: "ISSUE"
consumptions.forEach(...); // Type: "CONSUMPTION"

// Sort by date descending, limit to 100
const sortedTransactions = recentTransactions
  .sort((a, b) => new Date(b.date).getTime() - new Date(a.date).getTime())
  .slice(0, 100);
```

### 10.2 Latest Entry Dates

**Latest Consumption Date (Lines 584-598):**
```javascript
let maxConsumptionDate: Date | null = null;
consumptions.forEach((c: any) => {
  const rawDate = c.ConDate || c.condate || c.Condate || c.Date || c.date;
  if (rawDate) {
    const d = new Date(rawDate);
    if (!isNaN(d.getTime())) {
      if (!maxConsumptionDate || d > maxConsumptionDate) {
        maxConsumptionDate = d;
      }
    }
  }
});
```

**Similarly:** Latest Receive Date (Lines 600-615) and Latest Issue Date (Lines 617-632).

**Purpose:** Track data currency and reporting period coverage.

---

## 11. Edge Cases and Special Handling

### 11.1 Negative Stock Balances

**Default Behavior (Lines 189-200):**
```javascript
const remainingQty = bal.mainStoreSoh + bal.subStoreSoh;
if (remainingQty > 0 || (includeNegativeLots && remainingQty < 0)) {
  item.lots.push(...);
}
```

**Rules:**
- Negative lots excluded by default
- `includeNegativeLots = true`: Include for diagnostics
- Prevents distortion of stock availability metrics

### 11.2 Missing Field Values

**Quantity Defaults:**
```javascript
row.Quantity ?? row.quantity ?? row.Qty ?? row.qty ?? 0
```
- Missing quantity → 0 (safe default)

**Date Defaults:**
```javascript
r.ExDate ? new Date(r.ExDate).toLocaleDateString() : "No Expiry"
```
- Missing expiry → "No Expiry" (no alert generated)

**IssTo Defaults:**
```javascript
row.IssTo ?? row.issTo ?? undefined
```
- Missing IssTo → undefined (not issued to sub store)

### 11.3 Case Sensitivity

**All field accessors are case-insensitive:**
- DesID, desID, DesId, desId all supported
- Quantity, quantity, Qty, qty all supported
- Handles inconsistent source data formatting

### 11.4 Data Type Coercion

**Consistent Number Conversion:**
```javascript
Number(row.DesID)
Number(e.EID)
```

**Prevents:**
- String vs number comparison issues
- Map key mismatches
- Arithmetic errors

---

## 12. Critical Validation Rules

### 12.1 Formula Verification

**MOS Formula:**
```
✓ combinedStock / consumptionAverage
✓ Zero average → 0
✓ Rounded to 1 decimal place
```

**Consumption Average Formula:**
```
✓ totalConsumed / 6
✓ Rounded to 1 decimal place
✓ Zero consumption → 0
```

**Expiry Calculation:**
```
✓ Six-month window = end of 6th future month
✓ Expired: rawExDate ≤ referenceDate
✓ High risk: monthsLeft ≤ 3
✓ Medium risk: within 6 months
```

### 12.2 Data Integrity Rules

**ItemID → DesID Mapping:**
```
✓ Must be established from 5Receive
✓ Required for processing 6Issue and 7Consumption
✓ Missing mapping → transaction ignored
```

**Store Accounting:**
```
✓ All Receive → Main Store initially
✓ Issue reduces Main Store
✓ Issue with IssTo=5 → adds to Sub Store
✓ Consumption reduces Sub Store only if lot issued to sub store
```

**Lot Balance:**
```
✓ combinedSoh = mainStoreSoh + subStoreSoh
✓ Item SOH = sum of all lot balances
✓ Essential SOH = sum of all item balances in category
```

---

## 13. Code References Summary

| Component | Line Numbers | Key Variables |
|-----------|--------------|---------------|
| Field Accessors | 11-43 | getDesID, getItemID, getQuantity, getConQty, getIssTo |
| Essential Lookup | 46-49 | essentialsMap |
| Description Lookup | 52-59 | descriptionsMap |
| Item Summary Map | 62-76 | itemsSummaryMap |
| ItemID→DesID Mapping | 78-99 | itemIdToDesId |
| Lot Balances | 82-90, 184-203 | itemIdBalances, LotBalance |
| Receive Processing | 93-118 | receives table |
| Issue Processing | 130-158 | issues table, subStoreItemIds |
| Consumption Processing | 161-181 | consumptions table |
| Expiry Window | 206-209 | sixMonthsLimit |
| Average Consumption | 217 | averageConsumption formula |
| MOS Calculation | 218 | mos formula |
| Low Stock Alerts | 220-236 | MOS thresholds |
| Expiry Alerts | 238-258 | Severity levels |
| Timeline Events | 308-376 | TimelineEvent interface |
| Monthly Trends | 379-423 | trendsMap |
| Timeline Replay | 449-530 | Running balances |
| Transaction History | 534-582 | recentTransactions |
| Latest Dates | 584-632 | maxConsumptionDate, maxReceiveDate, maxIssueDate |

---

## End of Document

**Document Status:** Complete  
**Extraction Quality:** High confidence - all formulas, thresholds, and logic paths documented  
**Next Steps:** Use this specification to implement Python logistics calculations in Phase 5
