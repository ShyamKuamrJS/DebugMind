from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Text, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

# The database is one file called debugmind.db in your project folder
engine = create_engine("sqlite:///debugmind.db")


class Base(DeclarativeBase):
    pass


class Failure(Base):
    """One row per unique failure (one fingerprint)."""
    __tablename__ = "failures"

    fingerprint: Mapped[str] = mapped_column(String(20), primary_key=True)
    service: Mapped[str] = mapped_column(String(100))
    level: Mapped[str] = mapped_column(String(20))
    pattern: Mapped[str] = mapped_column(Text)
    total_count: Mapped[int] = mapped_column(Integer)   # times seen, all uploads together
    runs_seen: Mapped[int] = mapped_column(Integer)     # how many uploads it appeared in
    first_seen: Mapped[str] = mapped_column(String(30))
    last_seen: Mapped[str] = mapped_column(String(30))


class Analysis(Base):
    """The saved AI answer for a failure, so we don't ask twice."""
    __tablename__ = "analyses"

    fingerprint: Mapped[str] = mapped_column(String(20), primary_key=True)
    root_cause: Mapped[str] = mapped_column(Text)
    confidence: Mapped[str] = mapped_column(String(10))
    category: Mapped[str] = mapped_column(String(30))
    suggested_fix: Mapped[str] = mapped_column(Text)
    prevention: Mapped[str] = mapped_column(Text)
    source: Mapped[str] = mapped_column(String(10))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


def init_db():
    """Create the tables if they don't exist yet."""
    Base.metadata.create_all(engine)


def save_failure(group):
    """Add a failure, or update it if we've seen it before.
    Returns (is_new, runs_seen, total_count)."""
    with Session(engine) as s:
        f = s.get(Failure, group["fingerprint"])
        is_new = f is None
        if is_new:
            f = Failure(
                fingerprint=group["fingerprint"],
                service=group["service"],
                level=group["level"],
                pattern=group["pattern"],
                total_count=0,
                runs_seen=0,
                first_seen=group["first_seen"],
                last_seen=group["last_seen"],
            )
            s.add(f)
        f.total_count += group["count"]
        f.runs_seen += 1
        f.last_seen = group["last_seen"]
        s.commit()
        return is_new, f.runs_seen, f.total_count


def get_analysis(fingerprint):
    """Return a saved analysis as a dict, or None if there isn't one."""
    with Session(engine) as s:
        a = s.get(Analysis, fingerprint)
        if a is None:
            return None
        return {
            "root_cause": a.root_cause,
            "confidence": a.confidence,
            "category": a.category,
            "suggested_fix": a.suggested_fix,
            "prevention": a.prevention,
            "source": "saved",
        }


def save_analysis(fingerprint, analysis):
    """Store an AI analysis for later."""
    with Session(engine) as s:
        s.merge(Analysis(
            fingerprint=fingerprint,
            root_cause=analysis["root_cause"],
            confidence=analysis["confidence"],
            category=analysis["category"],
            suggested_fix=analysis["suggested_fix"],
            prevention=analysis["prevention"],
            source=analysis["source"],
        ))
        s.commit()


def list_failures():
    """All known failures, most frequent first."""
    with Session(engine) as s:
        rows = s.query(Failure).order_by(Failure.total_count.desc()).all()
        return [
            {"fingerprint": f.fingerprint, "service": f.service, "level": f.level,
             "pattern": f.pattern, "total_count": f.total_count, "runs_seen": f.runs_seen,
             "first_seen": f.first_seen, "last_seen": f.last_seen}
            for f in rows
        ]


if __name__ == "__main__":
    init_db()
    print("✅ Database ready: debugmind.db")
    failures = list_failures()
    print(f"Failures stored so far: {len(failures)}")
    for f in failures:
        print(f"  x{f['total_count']}  in {f['runs_seen']} uploads  |  {f['service']}: {f['pattern']}")