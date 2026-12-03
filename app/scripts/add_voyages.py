"""Add voyages from a plan file to one account's contracts.

The plan maps contract numbers to lists of from, to (LOCODEs), cosp_at, eosp_at (ISO times, UTC).
Run from the backend folder:
    python -m app.scripts.add_voyages <email> <plan.json>            (preview, nothing is saved)
    python -m app.scripts.add_voyages <email> <plan.json> --apply    (saves)

Keep the plan outside the repository: it is a real person's sea history.
"""

import argparse
import json
from datetime import datetime

from sqlalchemy import select,func
import app.main

from app.database import SessionLocal
from app.models.contract import Contract
from app.models.port import Port
from app.models.voyage import Voyage
from app.scripts.admin import find_user


def load_plan(path:str) -> dict[int,list[dict]]:
    """The plan file with contract numbers as integers"""
    with open(path,encoding="utf-8") as f:
        raw=json.load(f)
    plan={}
    for key,voyages in raw.items():
        plan[int(key)]=voyages
    return plan

def port_ids(db,plan:dict[int,list[dict]]) -> dict[str,int]:
    """Our port id for every locode in the plan,stops if one is missing"""
    codes=set()
    for voyages in plan.values():
        for voyage in voyages:
            codes.add(voyage["from"])
            codes.add(voyage["to"])
    query=select(Port.locode,Port.id).where(Port.locode.in_(codes))
    rows=db.execute(query).all()
    ids={}
    for locode,port_id in rows:
        ids[locode] = port_id
    missing=codes - set(ids)
    if missing:
        raise SystemExit(f"Ports not in the table : {', '.join(sorted(missing))}")
    return ids

def add_contract(
        db,
        user,
        contract_id: int,
        voyages: list[dict],
        ids: dict[str,int],
        apply: bool
) -> int:
    """Check one contract's voyages,print them and add them when applying;returns how many."""
    query=select(Contract).where(Contract.id == contract_id,Contract.user_id==user.id)
    contract=db.scalar(query)
    if contract is None:
        print(f"contract #{contract_id}: not this account's,skipped")
        return 0
    existing_query=select(func.count()).select_from(Voyage).where(Voyage.contract_id == contract.id)
    existing=db.scalar(existing_query)
    if existing > 0:
        print(f"contract #{contract.id}:already has {existing} voyages,skipped")
        return 0
    print(f"contract #{contract.id} {contract.vessel.name} {contract.start_date} -> {contract.end_date}: {len(voyages)} voyages")
    for voyage in voyages:
        cosp=datetime.fromisoformat(voyage["cosp_at"])
        eosp=datetime.fromisoformat(voyage["eosp_at"])
        # Contract dates are days: compare the voyage's days with them
        if cosp.date() < contract.start_date or (contract.end_date is not None and eosp.date() > contract.end_date):
            raise SystemExit(f"contract #{contract.id}: {voyage['from']} -> {voyage['to']} is outside the contract dates")
        if eosp <= cosp or voyage["from"] == voyage["to"]:
            raise SystemExit(f"contract #{contract.id}: {voyage['from']} -> {voyage['to']} on {cosp:%Y-%m-%d} is not a voyage")
        print(f"  {voyage['from']} -> {voyage['to']}  {cosp:%Y-%m-%d %H:%M} -> {eosp:%Y-%m-%d %H:%M} UTC")
        if apply:
            db.add(Voyage(
                user_id=user.id,
                contract_id=contract.id,
                from_port_id=ids[voyage["from"]],
                to_port_id=ids[voyage["to"]],
                cosp_at=cosp,
                eosp_at=eosp,
            ))
    return len(voyages)


def main():
    parser=argparse.ArgumentParser(description="Add planned voyages to one account's contracts")
    parser.add_argument("email")
    parser.add_argument("plan")
    parser.add_argument("--apply",action="store_true",help="save the voyages (without it, only a preview)")
    args=parser.parse_args()

    plan=load_plan(args.plan)
    db=SessionLocal()
    try:
        user=find_user(db,args.email)
        ids=port_ids(db,plan)
        total=0
        for contract_id in sorted(plan):
            total+=add_contract(db,user,contract_id,plan[contract_id],ids,args.apply)
        if args.apply:
            db.commit()
            print(f"{total} voyages saved")
        else:
            print(f"{total} voyages would be added. Nothing saved: run again with --apply")
    finally:
        db.close()


if __name__ == "__main__":
    main()
