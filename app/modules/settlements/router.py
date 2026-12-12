from uuid import UUID

from fastapi import APIRouter, Query, Response, status

from app.modules.settlements import service
from app.modules.settlements.schemas import GroupBalances, SettlementCreate, SettlementRead
from app.shared.dependencies import CurrentUser, DbSession

router = APIRouter(prefix="/groups/{group_id}", tags=["Balances & Settlements"])


@router.get("/balances", response_model=GroupBalances)
def get_balances(group_id: UUID, user: CurrentUser, db: DbSession) -> GroupBalances:
    return service.calculate_balances(db, user, group_id)


@router.post("/settlements", response_model=SettlementRead, status_code=status.HTTP_201_CREATED)
def create_settlement(
    group_id: UUID, data: SettlementCreate, user: CurrentUser, db: DbSession
) -> SettlementRead:
    return service.create_settlement(db, user, group_id, data)


@router.get("/settlements", response_model=list[SettlementRead])
def list_settlements(
    group_id: UUID,
    user: CurrentUser,
    db: DbSession,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> list[SettlementRead]:
    return service.list_settlements(db, user, group_id, limit, offset)


@router.delete("/settlements/{settlement_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_settlement(
    group_id: UUID, settlement_id: UUID, user: CurrentUser, db: DbSession
) -> Response:
    service.delete_settlement(db, user, group_id, settlement_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
