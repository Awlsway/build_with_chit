import { LmisItemSummary, LmisAlert, LmisTransaction, LmisDashboardData } from "../src/types";

export function computeLmisMetrics(rawLmisTables: any, fileName: string = "Simulated_LMIS_Data_Monywa.accdb", uploadDate: string = new Date().toISOString(), includeNegativeLots = false, expiryReferenceDate: Date = new Date()): LmisDashboardData {
  const descriptions = rawLmisTables["2Description"] || [];
  const essentials = rawLmisTables["Essential"] || [];
  const receives = rawLmisTables["5Receive"] || [];
  const issues = rawLmisTables["6Issue"] || [];
  const consumptions = rawLmisTables["7Consumption"] || [];

  // Robust field accessor helpers to handle case variations and different naming conventions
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

  const getItemID = (row: any): number | undefined => {
    if (row.itemID !== undefined) return Number(row.itemID);
    if (row.ItemID !== undefined) return Number(row.ItemID);
    if (row.ItemId !== undefined) return Number(row.ItemId);
    if (row.itemid !== undefined) return Number(row.itemid);
    return undefined;
  };

  const getQuantity = (row: any): number => {
    const val = row.Quantity ?? row.quantity ?? row.Qty ?? row.qty ?? 0;
    return Number(val);
  };

  const getConQty = (row: any): number => {
    const val = row.ConQty ?? row.conQty ?? row.Conqty ?? row.conqty ?? row.Quantity ?? row.quantity ?? 0;
    return Number(val);
  };

  const getIssTo = (row: any): string | number | undefined => {
    return row.IssTo ?? row.issTo ?? row.Issto ?? row.isstotal ?? row.IssToCode ?? undefined;
  };

  // Create lookup maps
  const essentialsMap = new Map();
  essentials.forEach((e: any) => {
    essentialsMap.set(Number(e.EID), e["Essential Name"] || e.EssentialName || "Unknown Category");
  });

  const descriptionsMap = new Map();
  descriptions.forEach((d: any) => {
    descriptionsMap.set(Number(d.DesID), {
      desID: Number(d.DesID),
      description: d.Description,
      eid: Number(d.EID),
      essentialName: essentialsMap.get(Number(d.EID)) || "Unknown Category",
    });
  });

  // Aggregate by Item Description
  const itemsSummaryMap = new Map();
  descriptions.forEach((d: any) => {
    itemsSummaryMap.set(Number(d.DesID), {
      desID: Number(d.DesID),
      description: d.Description,
      eid: Number(d.EID),
      essentialName: essentialsMap.get(Number(d.EID)) || "Unknown Category",
      totalReceived: 0,
      totalIssued: 0,
      totalConsumed: 0,
      mainStoreSoh: 0,
      subStoreSoh: 0,
      lots: [] as Array<{ lotNo: string; exDate: string; rawExDate: any; quantity: number; mainStoreSoh: number; subStoreSoh: number; remark: string }>
    });
  });

  // Build itemID ? DesID lookup from 5Receive (itemID is PK, links to 6Issue/7Consumption)
  const itemIdToDesId = new Map<number, number>();

  // Track stock balance per unique lot (ItemID)
  interface LotBalance {
    mainStoreSoh: number;
    subStoreSoh: number;
    lotNo: string;
    exDate: string;
    rawExDate: any;
    remark: string;
  }
  const itemIdBalances = new Map<number, LotBalance>();

  // Process Receives
  receives.forEach((r: any) => {
    const desID = getDesID(r);
    const itemID = getItemID(r);
    if (desID !== undefined) {
      if (itemID !== undefined) {
        itemIdToDesId.set(itemID, desID);
      }
      const item = itemsSummaryMap.get(desID);
      if (item) {
        const qty = getQuantity(r);
        item.totalReceived += qty;
        item.mainStoreSoh += qty;

        if (itemID !== undefined) {
          itemIdBalances.set(itemID, {
            mainStoreSoh: qty,
            subStoreSoh: 0,
            lotNo: r.LotNo || r.lotNo || "N/A",
            exDate: r.ExDate ? new Date(r.ExDate).toLocaleDateString() : (r.exDate ? new Date(r.exDate).toLocaleDateString() : "No Expiry"),
            rawExDate: r.ExDate ? new Date(r.ExDate) : (r.exDate ? new Date(r.exDate) : null),
            remark: r.Remark || r.remark || ""
          });
        }
      }
    }
  });

  // Helper to resolve DesID from itemID via 5Receive lookup (6Issue/7Consumption use ItemID only)
  const resolveDesId = (row: any): number | undefined => {
    const itemID = getItemID(row);
    if (itemID !== undefined && itemIdToDesId.has(itemID)) {
      return itemIdToDesId.get(itemID);
    }
    return undefined;
  };

  // Process Issues — linked via itemID ? 5Receive ? DesID
  const subStoreItemIds = new Set<number>();
  issues.forEach((i: any) => {
    const desID = resolveDesId(i);
    const itemID = getItemID(i);
    if (desID !== undefined) {
      const item = itemsSummaryMap.get(desID);
      if (item) {
        const qty = getQuantity(i);
        item.totalIssued += qty;
        item.mainStoreSoh -= qty;

        // Deduct lot-level main store balance
        if (itemID !== undefined && itemIdBalances.has(itemID)) {
          itemIdBalances.get(itemID)!.mainStoreSoh -= qty;
        }

        const issTo = getIssTo(i);
        if (issTo !== undefined && (Number(issTo) === 5 || String(issTo) === "5")) {
          item.subStoreSoh += qty;
          subStoreItemIds.add(itemID);

          // Add lot-level sub store balance
          if (itemID !== undefined && itemIdBalances.has(itemID)) {
            itemIdBalances.get(itemID)!.subStoreSoh += qty;
          }
        }
      }
    }
  });

  // Process Consumptions — linked via itemID ? 5Receive ? DesID
  consumptions.forEach((c: any) => {
    const desID = resolveDesId(c);
    const itemID = getItemID(c);
    if (desID !== undefined) {
      const item = itemsSummaryMap.get(desID);
      if (item) {
        const qty = getConQty(c);
        item.totalConsumed += qty;

        // Deduct from sub store only if this specific batch (ItemID) was issued to sub store
        if (subStoreItemIds.has(itemID)) {
          item.subStoreSoh -= qty;

          // Deduct lot-level sub store balance
          if (itemID !== undefined && itemIdBalances.has(itemID)) {
            itemIdBalances.get(itemID)!.subStoreSoh -= qty;
          }
        }
      }
    }
  });

  // Populate item.lots with actual remaining SOH per lot
  itemIdBalances.forEach((bal, itemID) => {
    const desID = itemIdToDesId.get(itemID);
    if (desID !== undefined) {
      const item = itemsSummaryMap.get(desID);
      if (item) {
        const remainingQty = bal.mainStoreSoh + bal.subStoreSoh;
        if (remainingQty > 0 || (includeNegativeLots && remainingQty < 0)) {
          item.lots.push({
            lotNo: bal.lotNo,
            exDate: bal.exDate,
            rawExDate: bal.rawExDate,
            quantity: remainingQty,
            mainStoreSoh: bal.mainStoreSoh,
            subStoreSoh: bal.subStoreSoh,
            remark: bal.remark
          });
        }
      }
    }
  });

  // Expiry window (6 months) and low stock check
  const lowStockThreshold = 200;
  const referenceDate = new Date(expiryReferenceDate);
  const sixMonthsLimit = new Date(referenceDate.getFullYear(), referenceDate.getMonth() + 7, 0, 23, 59, 59, 999);

  const alerts: LmisAlert[] = [];
  const itemsSummaryList = Array.from(itemsSummaryMap.values()) as LmisItemSummary[];

  itemsSummaryList.forEach((item: LmisItemSummary) => {
    const combinedSoh = item.mainStoreSoh + item.subStoreSoh;
    // MOS: Months of Stock based on average monthly consumption
    const periodMonths = 6;
    item.averageConsumption = Math.round((item.totalConsumed / periodMonths) * 10) / 10;
    item.mos = item.averageConsumption > 0 ? Math.round((combinedSoh / item.averageConsumption) * 10) / 10 : 0;

    if (item.mos < 1.0) {
      alerts.push({
        type: "LOW_STOCK",
        item: item.description,
        essentialName: item.essentialName,
        message: `Critical stockout risk! Combined stock (${combinedSoh}) covers only ${item.mos} months of supply.`,
        value: combinedSoh
      });
    } else if (item.mos < 2.0) {
      alerts.push({
        type: "LOW_STOCK",
        item: item.description,
        essentialName: item.essentialName,
        message: `Reorder needed! Combined stock (${combinedSoh}) covers ${item.mos} months of supply.`,
        value: combinedSoh
      });
    }

    item.lots.forEach((lot: any) => {
      if (lot.rawExDate) {
        const isExpired = lot.rawExDate <= referenceDate;
        const isWithinSixMonths = lot.rawExDate <= sixMonthsLimit;

        if (isWithinSixMonths) {
          const monthsLeft = Math.round((lot.rawExDate.getTime() - referenceDate.getTime()) / (1000 * 60 * 60 * 24 * 30.5));
          alerts.push({
            type: "EXPIRY",
            item: item.description,
            lotNo: lot.lotNo,
            exDate: lot.exDate,
            lotBalance: lot.quantity,
            message: isExpired
              ? `Expired on ${lot.exDate} (Lot: ${lot.lotNo})`
              : `Expiry warning! Expiring soon on ${lot.exDate} (~${monthsLeft} months left, Lot: ${lot.lotNo} is within the 6-month safety window)`,
            severity: isExpired ? "critical" : monthsLeft <= 3 ? "high" : "medium"
          });
        }
      }
    });
  });

  // Aggregate by Essential Item
  const essentialSummaryMap = new Map();
  essentials.forEach((e: any) => {
    essentialSummaryMap.set(Number(e.EID), {
      eid: Number(e.EID),
      essentialName: e["Essential Name"] || e.EssentialName || "Unknown Category",
      totalReceived: 0,
      totalIssued: 0,
      totalConsumed: 0,
      averageConsumption: 0,
      mos: 0,
      mainStoreSoh: 0,
      subStoreSoh: 0,
      status: 'Optimal'
    });
  });

  itemsSummaryList.forEach((item) => {
    const descInfo = descriptions.find((d: any) => Number(d.DesID) === item.desID);
    if (descInfo) {
      const eid = Number(descInfo.EID || descInfo.eid);
      const ess = essentialSummaryMap.get(eid);
      if (ess) {
        ess.totalReceived += item.totalReceived;
        ess.totalIssued += item.totalIssued;
        ess.totalConsumed += item.totalConsumed;
        ess.mainStoreSoh += item.mainStoreSoh;
        ess.subStoreSoh += item.subStoreSoh;
      }
    }
  });

  const essentialsSummaryList = (Array.from(essentialSummaryMap.values()) as any[])
    .filter(ess => ess.essentialName !== "Unknown Category");
  essentialsSummaryList.forEach((ess: any) => {
    const combinedSoh = ess.mainStoreSoh + ess.subStoreSoh;
    ess.averageConsumption = ess.totalConsumed > 0 ? Math.round((ess.totalConsumed / 6) * 10) / 10 : 0;
    ess.mos = ess.averageConsumption > 0 ? Math.round((combinedSoh / ess.averageConsumption) * 10) / 10 : 0;
    if (ess.mos < 1.0) {
      ess.status = 'Low Stock';
    } else if (ess.mos < 2.0) {
      ess.status = 'Reorder Warning';
    } else {
      ess.status = 'Optimal';
    }
  });

  // 1. Collect all Receive, Issue, and Consumption events
  interface TimelineEvent {
    date: Date;
    type: 'RECEIVE' | 'ISSUE' | 'CONSUMPTION';
    desID: number;
    itemID: number;
    qty: number;
    issTo?: string | number;
  }

  const events: TimelineEvent[] = [];

  receives.forEach((r: any) => {
    const desID = getDesID(r);
    const itemID = getItemID(r);
    const rawDate = r.RDate || r.rdate || r.Rdate;
    if (desID !== undefined && itemID !== undefined && rawDate) {
      const date = new Date(rawDate);
      if (!isNaN(date.getTime())) {
        events.push({
          date,
          type: 'RECEIVE',
          desID,
          itemID,
          qty: getQuantity(r)
        });
      }
    }
  });

  issues.forEach((i: any) => {
    const desID = resolveDesId(i);
    const itemID = getItemID(i);
    const rawDate = i.IssDate || i.issDate || i.Issdate;
    if (desID !== undefined && itemID !== undefined && rawDate) {
      const date = new Date(rawDate);
      if (!isNaN(date.getTime())) {
        events.push({
          date,
          type: 'ISSUE',
          desID,
          itemID,
          qty: getQuantity(i),
          issTo: getIssTo(i)
        });
      }
    }
  });

  consumptions.forEach((c: any) => {
    const desID = resolveDesId(c);
    const itemID = getItemID(c);
    const rawDate = c.ConDate || c.condate || c.Condate || c.Date || c.date;
    if (desID !== undefined && itemID !== undefined && rawDate) {
      const date = new Date(rawDate);
      if (!isNaN(date.getTime())) {
        events.push({
          date,
          type: 'CONSUMPTION',
          desID,
          itemID,
          qty: getConQty(c)
        });
      }
    }
  });

  // Sort events chronologically
  events.sort((a, b) => a.date.getTime() - b.date.getTime());

  // Find all unique months represented in consumption events (excluding Unknown Category)
  const monthDates = new Map<string, { year: number; month: number; sortKey: number }>();
  events.forEach(e => {
    if (e.type === 'CONSUMPTION') {
      const itemInfo = descriptionsMap.get(e.desID);
      if (itemInfo && itemInfo.essentialName !== "Unknown Category") {
        const monthKey = e.date.toLocaleDateString("en-US", { year: "numeric", month: "short" });
        if (!monthDates.has(monthKey)) {
          monthDates.set(monthKey, {
            year: e.date.getFullYear(),
            month: e.date.getMonth(),
            sortKey: e.date.getFullYear() * 12 + e.date.getMonth()
          });
        }
      }
    }
  });

  const sortedMonths = Array.from(monthDates.values()).sort((a, b) => a.sortKey - b.sortKey);

  // Pre-populate trend map with consumption and balance placeholders
  const trendsMap = new Map<string, any>();
  sortedMonths.forEach(m => {
    const monthKey = new Date(m.year, m.month, 1).toLocaleDateString("en-US", { year: "numeric", month: "short" });
    trendsMap.set(monthKey, {
      month: monthKey,
      sortKey: m.sortKey,
      consumption: {
        total: 0,
        categories: {} as Record<string, number>
      },
      balance: {
        total: 0,
        categories: {} as Record<string, number>
      }
    });

    // Initialize categories
    essentials.forEach((essEntry: any) => {
      const name = essEntry["Essential Name"] || essEntry.EssentialName;
      if (name && name !== "Unknown Category") {
        trendsMap.get(monthKey)!.consumption.categories[name] = 0;
        trendsMap.get(monthKey)!.balance.categories[name] = 0;
      }
    });
  });

  // Track running lot balances during replay
  interface RunningLotBal {
    mainStoreSoh: number;
    subStoreSoh: number;
    isIssuedToSubStore: boolean;
  }
  const runningLotBalances = new Map<number, RunningLotBal>();

  // Helper to get total combined SOH for a category at current moment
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

  // Replay chronological timeline
  let currentMonthIdx = 0;
  events.forEach(e => {
    // Before processing, check if we have crossed any end-of-month boundaries
    while (currentMonthIdx < sortedMonths.length) {
      const m = sortedMonths[currentMonthIdx];
      const endOfMonthDate = new Date(m.year, m.month + 1, 0, 23, 59, 59, 999);
      if (e.date > endOfMonthDate) {
        const monthKey = new Date(m.year, m.month, 1).toLocaleDateString("en-US", { year: "numeric", month: "short" });
        const trend = trendsMap.get(monthKey);
        if (trend) {
          let totalSoh = 0;
          essentials.forEach((essEntry: any) => {
            const name = essEntry["Essential Name"] || essEntry.EssentialName;
            if (name && name !== "Unknown Category") {
              const catSoh = getCategorySoh(name);
              trend.balance.categories[name] = catSoh;
              totalSoh += catSoh;
            }
          });
          trend.balance.total = totalSoh;
        }
        currentMonthIdx++;
      } else {
        break;
      }
    }

    const itemInfo = descriptionsMap.get(e.desID);
    const category = itemInfo ? itemInfo.essentialName : "Unknown Category";
    if (category === "Unknown Category") {
      // Exclude non-essential items consistently from both trends!
      return;
    }

    // Process transaction impact on running stock balance
    if (!runningLotBalances.has(e.itemID)) {
      runningLotBalances.set(e.itemID, { mainStoreSoh: 0, subStoreSoh: 0, isIssuedToSubStore: false });
    }
    const lot = runningLotBalances.get(e.itemID)!;

    if (e.type === 'RECEIVE') {
      lot.mainStoreSoh += e.qty;
    } else if (e.type === 'ISSUE') {
      lot.mainStoreSoh -= e.qty;
      if (e.issTo !== undefined && (Number(e.issTo) === 5 || String(e.issTo) === "5")) {
        lot.subStoreSoh += e.qty;
        lot.isIssuedToSubStore = true;
      }
    } else if (e.type === 'CONSUMPTION') {
      if (lot.isIssuedToSubStore) {
        lot.subStoreSoh -= e.qty;
      }

      // Record monthly consumption
      const monthKey = e.date.toLocaleDateString("en-US", { year: "numeric", month: "short" });
      const trend = trendsMap.get(monthKey);
      if (trend) {
        trend.consumption.total += e.qty;
        trend.consumption.categories[category] = (trend.consumption.categories[category] || 0) + e.qty;
      }
    }
  });

  // Record SOH balance for any remaining months
  while (currentMonthIdx < sortedMonths.length) {
    const m = sortedMonths[currentMonthIdx];
    const monthKey = new Date(m.year, m.month, 1).toLocaleDateString("en-US", { year: "numeric", month: "short" });
    const trend = trendsMap.get(monthKey);
    if (trend) {
      let totalSoh = 0;
      essentials.forEach((essEntry: any) => {
        const name = essEntry["Essential Name"] || essEntry.EssentialName;
        if (name && name !== "Unknown Category") {
          const catSoh = getCategorySoh(name);
          trend.balance.categories[name] = catSoh;
          totalSoh += catSoh;
        }
      });
      trend.balance.total = totalSoh;
    }
    currentMonthIdx++;
  }

  const consumptionTrends = Array.from(trendsMap.values()).sort((a, b) => a.sortKey - b.sortKey);

  // Compile transactions list
  const recentTransactions: LmisTransaction[] = [];

  receives.forEach((r: any) => {
    const desID = getDesID(r);
    if (desID !== undefined) {
      const item = descriptionsMap.get(desID);
      recentTransactions.push({
        date: r.RDate ? new Date(r.RDate).toLocaleDateString() : "N/A",
        type: "RECEIVE",
        item: item?.description || "Unknown Item",
        quantity: getQuantity(r),
        details: `Form: ${r.FormNo || "N/A"} | Lot: ${r.LotNo || "N/A"} (Exp: ${r.ExDate ? new Date(r.ExDate).toLocaleDateString() : "N/A"})`
      });
    }
  });

  issues.forEach((i: any) => {
    const desID = getDesID(i);
    if (desID !== undefined) {
      const item = descriptionsMap.get(desID);
      recentTransactions.push({
        date: i.IssDate ? new Date(i.IssDate).toLocaleDateString() : "N/A",
        type: "ISSUE",
        item: item?.description || "Unknown Item",
        quantity: getQuantity(i),
        details: `Form: ${i.IssFormNo || "N/A"} | Issued To: Store ${i.IssTo || "N/A"}`
      });
    }
  });

  consumptions.forEach((c: any) => {
    const desID = getDesID(c);
    if (desID !== undefined) {
      const item = descriptionsMap.get(desID);
      recentTransactions.push({
        date: c.ConDate ? new Date(c.ConDate).toLocaleDateString() : "N/A",
        type: "CONSUMPTION",
        item: item?.description || "Unknown Item",
        quantity: getConQty(c),
        details: `Form: ${c.FormNo || "N/A"} | Location Code: ${c.Location || "N/A"}`
      });
    }
  });

  const sortedTransactions = recentTransactions
    .sort((a, b) => new Date(b.date).getTime() - new Date(a.date).getTime())
    .slice(0, 100);

  // Compute the latest data entered date from 7Consumption (max ConDate)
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
  const latestConsumptionDate = maxConsumptionDate
    ? maxConsumptionDate.toLocaleDateString("en-US", { year: 'numeric', month: 'short', day: 'numeric' })
    : "N/A";

  // Compute latest date from 5Receive (max RDate)
  let maxReceiveDate: Date | null = null;
  receives.forEach((r: any) => {
    const rawDate = r.RDate || r.rdate || r.Rdate;
    if (rawDate) {
      const d = new Date(rawDate);
      if (!isNaN(d.getTime())) {
        if (!maxReceiveDate || d > maxReceiveDate) {
          maxReceiveDate = d;
        }
      }
    }
  });
  const latestReceiveDate = maxReceiveDate
    ? maxReceiveDate.toLocaleDateString("en-US", { year: 'numeric', month: 'short', day: 'numeric' })
    : "N/A";

  // Compute latest date from 6Issue (max IssDate)
  let maxIssueDate: Date | null = null;
  issues.forEach((i: any) => {
    const rawDate = i.IssDate || i.issDate || i.Issdate;
    if (rawDate) {
      const d = new Date(rawDate);
      if (!isNaN(d.getTime())) {
        if (!maxIssueDate || d > maxIssueDate) {
          maxIssueDate = d;
        }
      }
    }
  });
  const latestIssueDate = maxIssueDate
    ? maxIssueDate.toLocaleDateString("en-US", { year: 'numeric', month: 'short', day: 'numeric' })
    : "N/A";

  // Calculate essentials based on the items
  const essentialMap = new Map();
  itemsSummaryMap.forEach((item: any) => {
    const name = item.essentialName;
    if (!essentialMap.has(name)) {
      essentialMap.set(name, {
        eid: item.eid,
        essentialName: name,
        totalReceived: 0,
        totalIssued: 0,
        totalConsumed: 0,
        mainStoreSoh: 0,
        subStoreSoh: 0,
        status: 'Optimal'
      });
    }
    const ess = essentialMap.get(name);
    ess.totalReceived += item.totalReceived;
    ess.totalIssued += item.totalIssued;
    ess.totalConsumed += item.totalConsumed;
    ess.mainStoreSoh += item.mainStoreSoh;
    ess.subStoreSoh += item.subStoreSoh;
  });

  const essentialsList = Array.from(essentialMap.values()).filter((ess: any) => ess.essentialName !== "Unknown Category");
  essentialsList.forEach((ess: any) => {
    const combinedSoh = ess.mainStoreSoh + ess.subStoreSoh;
    ess.averageConsumption = ess.totalConsumed > 0 ? Math.round((ess.totalConsumed / 6) * 10) / 10 : 0;
    ess.mos = ess.averageConsumption > 0 ? Math.round((combinedSoh / ess.averageConsumption) * 10) / 10 : 0;
    if (ess.mos < 1.0) {
      ess.status = 'Low Stock';
    } else if (ess.mos < 2.0) {
      ess.status = 'Reorder Warning';
    } else {
      ess.status = 'Optimal';
    }
  });

  return {
    fileName,
    uploadDate,
    reportingPeriod: "Jan-Jun 2026",
    latestEntryDate: latestConsumptionDate,
    latestReceiveDate: latestReceiveDate ? new Date(latestReceiveDate).toLocaleDateString() : undefined,
    latestIssueDate: latestIssueDate ? new Date(latestIssueDate).toLocaleDateString() : undefined,
    latestConsumptionDate: latestConsumptionDate ? new Date(latestConsumptionDate).toLocaleDateString() : undefined,
    items: Array.from(itemsSummaryMap.values()),
    essentials: essentialsList,
    alerts,
    trends: consumptionTrends,
    transactions: sortedTransactions
  };
}
