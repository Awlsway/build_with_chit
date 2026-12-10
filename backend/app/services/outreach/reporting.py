"""Service for privacy-safe Outreach reporting."""
from typing import Optional
from pathlib import Path


class ReportingService:
    """Service for Outreach reporting with privacy controls."""

    def __init__(self, worker_repo, hotspot_repo, encounter_repo):
        """Initialize reporting service.

        Args:
            worker_repo: WorkerRepository instance
            hotspot_repo: HotspotRepository instance
            encounter_repo: EncounterRepository instance
        """
        self.worker_repo = worker_repo
        self.hotspot_repo = hotspot_repo
        self.encounter_repo = encounter_repo

    def get_summary(
        self,
        month: Optional[str] = None,
        worker_id: Optional[str] = None,
        hotspot_id: Optional[str] = None
    ) -> dict:
        """Get service summary with aggregated counts.

        Args:
            month: Filter by month (YYYY-MM format)
            worker_id: Filter by worker
            hotspot_id: Filter by hotspot

        Returns:
            Summary dict with total encounters and breakdowns by worker/hotspot/test
        """
        # Build date range from month
        date_from = None
        date_to = None
        if month:
            # Month format: YYYY-MM
            date_from = f"{month}-01"
            # Last day of month (approximate with next month's first day - 1)
            year, month_num = month.split('-')
            year = int(year)
            month_num = int(month_num)
            if month_num == 12:
                date_to = f"{year + 1}-01-01"
            else:
                date_to = f"{year}-{month_num + 1:02d}-01"

        # Get all encounters matching filters
        encounters = self.encounter_repo.query_encounters(
            worker_id=worker_id,
            hotspot_id=hotspot_id,
            date_from=date_from,
            date_to=date_to if date_to else None,
            include_deleted=False,
            limit=100000  # High limit to get all for aggregation
        )

        # If we have a date_to that's the first of next month, exclude it
        if date_to:
            encounters = [e for e in encounters if e['visit_date'] < date_to]

        total_encounters = len(encounters)

        # Aggregate by worker
        by_worker = {}
        for enc in encounters:
            wid = enc['worker_id']
            if wid not in by_worker:
                worker = self.worker_repo.get_active_worker(wid)
                by_worker[wid] = {
                    'worker_id': wid,
                    'worker_name': worker['username'] if worker else 'Unknown',
                    'count': 0
                }
            by_worker[wid]['count'] += 1

        # Aggregate by hotspot
        by_hotspot = {}
        for enc in encounters:
            hid = enc['hotspot_id']
            if hid not in by_hotspot:
                hotspot = self.hotspot_repo.get_active_hotspot(hid)
                by_hotspot[hid] = {
                    'hotspot_id': hid,
                    'hotspot_name': hotspot['name'] if hotspot else 'Unknown',
                    'count': 0
                }
            by_hotspot[hid]['count'] += 1

        # Aggregate by test results (count performed tests)
        test_counts = {
            'hiv_tested': 0,
            'hiv_reactive': 0,
            'hcv_tested': 0,
            'hcv_reactive': 0,
            'hbv_tested': 0,
            'hbv_reactive': 0,
            'syphilis_tested': 0,
            'syphilis_reactive': 0
        }

        for enc in encounters:
            # HIV
            if self._is_performed_test(enc.get('hiv')):
                test_counts['hiv_tested'] += 1
                if self._is_reactive(enc.get('hiv')):
                    test_counts['hiv_reactive'] += 1
            # HCV
            if self._is_performed_test(enc.get('hcv')):
                test_counts['hcv_tested'] += 1
                if self._is_reactive(enc.get('hcv')):
                    test_counts['hcv_reactive'] += 1
            # HBV
            if self._is_performed_test(enc.get('hbv')):
                test_counts['hbv_tested'] += 1
                if self._is_reactive(enc.get('hbv')):
                    test_counts['hbv_reactive'] += 1
            # Syphilis
            if self._is_performed_test(enc.get('syphilis')):
                test_counts['syphilis_tested'] += 1
                if self._is_reactive(enc.get('syphilis')):
                    test_counts['syphilis_reactive'] += 1

        return {
            'month': month,
            'total_encounters': total_encounters,
            'by_worker': sorted(by_worker.values(), key=lambda x: x['worker_name']),
            'by_hotspot': sorted(by_hotspot.values(), key=lambda x: x['hotspot_name']),
            'test_counts': test_counts
        }

    def get_records(
        self,
        month: Optional[str] = None,
        worker_id: Optional[str] = None,
        hotspot_id: Optional[str] = None,
        page: int = 1,
        page_size: int = 25
    ) -> dict:
        """Get encounter records with privacy filtering.

        Args:
            month: Filter by month (YYYY-MM format)
            worker_id: Filter by worker
            hotspot_id: Filter by hotspot
            page: Page number (1-indexed)
            page_size: Records per page

        Returns:
            Dict with records list and pagination info
        """
        # Build date range from month
        date_from = None
        date_to = None
        if month:
            date_from = f"{month}-01"
            year, month_num = month.split('-')
            year = int(year)
            month_num = int(month_num)
            if month_num == 12:
                date_to = f"{year + 1}-01-01"
            else:
                date_to = f"{year}-{month_num + 1:02d}-01"

        # Calculate offset
        offset = (page - 1) * page_size

        # Get total count
        total_count = self.encounter_repo.count_encounters(
            worker_id=worker_id,
            hotspot_id=hotspot_id,
            date_from=date_from,
            date_to=date_to,
            include_deleted=False
        )

        # Adjust count if we have date_to
        if date_to:
            # Need to get all and filter, then count
            all_encounters = self.encounter_repo.query_encounters(
                worker_id=worker_id,
                hotspot_id=hotspot_id,
                date_from=date_from,
                date_to=date_to,
                include_deleted=False,
                limit=100000
            )
            filtered = [e for e in all_encounters if e['visit_date'] < date_to]
            total_count = len(filtered)

        # Get encounters
        encounters = self.encounter_repo.query_encounters(
            worker_id=worker_id,
            hotspot_id=hotspot_id,
            date_from=date_from,
            date_to=date_to,
            include_deleted=False,
            limit=page_size,
            offset=offset
        )

        # Filter by exact month boundary if needed
        if date_to:
            encounters = [e for e in encounters if e['visit_date'] < date_to]

        # Build privacy-safe records
        records = []
        for enc in encounters:
            # Get worker and hotspot names
            worker = self.worker_repo.get_active_worker(enc['worker_id'])
            hotspot = self.hotspot_repo.get_active_hotspot(enc['hotspot_id'])

            # Build test results
            test_results = []
            if enc.get('hiv'):
                test_results.append({'test': 'HIV', 'result': self._normalize_test_result(enc['hiv'])})
            if enc.get('hcv'):
                test_results.append({'test': 'HCV', 'result': self._normalize_test_result(enc['hcv'])})
            if enc.get('hbv'):
                test_results.append({'test': 'HBV', 'result': self._normalize_test_result(enc['hbv'])})
            if enc.get('syphilis'):
                test_results.append({'test': 'Syphilis', 'result': self._normalize_test_result(enc['syphilis'])})

            # Privacy-safe record (NO client_code, NO remark, NO GPS)
            records.append({
                'encounter_id': enc['encounter_id'],
                'visit_date': enc['visit_date'],
                'worker_name': worker['username'] if worker else 'Unknown',
                'hotspot_name': hotspot['name'] if hotspot else 'Unknown',
                'client_kind': enc.get('client_kind'),
                'user_type': enc.get('user_type'),
                'gender': enc.get('gender'),
                'test_results': test_results,
                'distributions': {
                    '3cc': enc.get('dist_3cc', 0),
                    '1cc': enc.get('dist_1cc', 0),
                    'lds': enc.get('dist_lds', 0),
                    'alcohol_swab': enc.get('dist_alcohol_swab', 0),
                    'sterile_water': enc.get('dist_sterile_water', 0),
                    'condom': enc.get('dist_condom', 0)
                },
                'referred_to_dic': enc.get('refer_dic', 0) == 1
            })

        # Calculate pagination
        total_pages = (total_count + page_size - 1) // page_size if total_count > 0 else 0

        return {
            'records': records,
            'pagination': {
                'page': page,
                'page_size': page_size,
                'total_count': total_count,
                'total_pages': total_pages
            }
        }

    def get_available_months(self) -> list[str]:
        """Get distinct months with encounter data.

        Returns:
            List of month strings in YYYY-MM format, sorted descending
        """
        # Get all active encounters
        encounters = self.encounter_repo.query_encounters(
            include_deleted=False,
            limit=100000
        )

        # Extract unique months
        months = set()
        for enc in encounters:
            visit_date = enc['visit_date']
            if visit_date and len(visit_date) >= 7:
                month = visit_date[:7]  # YYYY-MM
                months.add(month)

        return sorted(months, reverse=True)

    def get_filter_options(self, month: Optional[str] = None) -> dict:
        """Get available filter options for a month.

        Args:
            month: Month to get options for (YYYY-MM format)

        Returns:
            Dict with workers and hotspots lists
        """
        # Build date range from month
        date_from = None
        date_to = None
        if month:
            date_from = f"{month}-01"
            year, month_num = month.split('-')
            year = int(year)
            month_num = int(month_num)
            if month_num == 12:
                date_to = f"{year + 1}-01-01"
            else:
                date_to = f"{year}-{month_num + 1:02d}-01"

        # Get encounters for this month
        encounters = self.encounter_repo.query_encounters(
            date_from=date_from,
            date_to=date_to,
            include_deleted=False,
            limit=100000
        )

        # Filter by exact month boundary
        if date_to:
            encounters = [e for e in encounters if e['visit_date'] < date_to]

        # Extract unique workers and hotspots
        worker_ids = set(e['worker_id'] for e in encounters)
        hotspot_ids = set(e['hotspot_id'] for e in encounters)

        # Get worker details
        workers = []
        for wid in worker_ids:
            worker = self.worker_repo.get_active_worker(wid)
            if worker:
                workers.append({
                    'worker_id': wid,
                    'worker_name': worker['username']
                })

        # Get hotspot details
        hotspots = []
        for hid in hotspot_ids:
            hotspot = self.hotspot_repo.get_active_hotspot(hid)
            if hotspot:
                hotspots.append({
                    'hotspot_id': hid,
                    'hotspot_name': hotspot['name']
                })

        return {
            'workers': sorted(workers, key=lambda x: x['worker_name']),
            'hotspots': sorted(hotspots, key=lambda x: x['hotspot_name'])
        }

    def _normalize_test_result(self, result: Optional[str]) -> str:
        """Normalize test result for display.

        Args:
            result: Raw test result value

        Returns:
            Normalized result string
        """
        if not result:
            return 'Not Tested'

        # Normalize common variations
        result_lower = result.lower()
        if result_lower in ['non reactive', 'non-reactive', 'nonreactive']:
            return 'Non-Reactive'
        elif result_lower in ['reactive']:
            return 'Reactive'
        elif result_lower in ['inconclusive']:
            return 'Inconclusive'
        elif result_lower in ['no', 'not done', 'not tested']:
            return 'Not Tested'
        else:
            return result

    def _is_performed_test(self, result: Optional[str]) -> bool:
        """Check if test was performed.

        Args:
            result: Test result value

        Returns:
            True if test was performed, False otherwise
        """
        if not result:
            return False

        result_lower = result.lower()
        return result_lower not in ['no', 'not done', 'not tested', '']

    def _is_reactive(self, result: Optional[str]) -> bool:
        """Check if test result is reactive.

        Args:
            result: Test result value

        Returns:
            True if reactive, False otherwise
        """
        if not result:
            return False

        return result.lower() == 'reactive'
