"""
Dashboard Statistics and Aggregations Module.
"""
from datetime import datetime, timezone
from database import get_collections

class DashboardModel:
    """Aggregates real-time statistics from MongoDB collections."""

    @staticmethod
    def get_statistics() -> dict:
        """
        Compute dashboard metrics directly from MongoDB.
        No hardcoded sample numbers.
        """
        cols = get_collections()
        default_stats = {
            "total_books": 0,
            "total_copies": 0,
            "available_copies": 0,
            "issued_copies": 0,
            "total_students": 0,
            "overdue_books": 0,
            "database_connected": False
        }

        if not cols:
            return default_stats

        try:
            # 1. Total unique book titles
            total_books = cols["books"].count_documents({})

            # 2. Total copies and Available copies sum via aggregation
            pipeline = [
                {
                    "$group": {
                        "_id": None,
                        "sum_total": {"$sum": "$total_copies"},
                        "sum_available": {"$sum": "$available_copies"}
                    }
                }
            ]
            agg_result = list(cols["books"].aggregate(pipeline))
            total_copies = agg_result[0]["sum_total"] if agg_result else 0
            available_copies = agg_result[0]["sum_available"] if agg_result else 0

            # 3. Currently issued copies
            issued_copies = cols["issue_records"].count_documents({"status": "Issued"})

            # 4. Total registered students
            total_students = cols["students"].count_documents({})

            # 5. Overdue books count
            now = datetime.now(timezone.utc)
            overdue_books = cols["issue_records"].count_documents({
                "status": "Issued",
                "due_date": {"$lt": now}
            })

            return {
                "total_books": total_books,
                "total_copies": total_copies,
                "available_copies": available_copies,
                "issued_copies": issued_copies,
                "total_students": total_students,
                "overdue_books": overdue_books,
                "database_connected": True
            }
        except Exception as e:
            print(f"[!] Error calculating dashboard stats: {e}")
            default_stats["database_connected"] = False
            return default_stats
