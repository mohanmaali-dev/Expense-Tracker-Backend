# Expense Tracker Requirements

## Product scope

The first release supports both private personal spending and shared group expenses. A registered
user can record expenses without creating a group, review spending summaries, create groups, add
other registered users, split shared expenses, see who owes whom, and record settlements.

## Personal expense tracking

- Personal expenses belong only to the authenticated user and are never visible to group members.
- A personal expense records a title, positive amount, date, optional description, and category.
- Users can create, update, list, filter, and delete their personal expenses.
- List filters support date range and category with offset/limit pagination.
- Spending summaries provide total amount, expense count, and category breakdown for a date range.
- When no summary dates are supplied, the current calendar month is used.
- New and existing users receive Food, Transport, Housing, Shopping, Bills, Health,
  Entertainment, and Other personal categories.
- Users can add, update, and archive their own categories. Archiving does not alter history.

## Identity and email

- Registration sends a six-digit email OTP.
- Users must verify their email before login or group membership.
- OTPs expire after ten minutes by default and permit five attempts.
- Refresh tokens rotate and can be revoked per session or for all sessions.
- Email supports a console backend for development and SMTP for production.

## Roles and permissions

- **Owner:** full group access, including deletion and member/role management.
- **Admin:** can add/remove regular members and manage any expense.
- **Member:** can view group data and create expenses; can edit/delete expenses they created.
- A group must always have one owner. The owner cannot be removed in this release.

## Shared expense rules

- Money uses a positive decimal value with at most two decimal places.
- Every payer and participant must already be a member of the group.
- Splits support `equal`, `exact`, and `percentage` methods.
- Exact amounts must total the expense amount. Percentages must total 100.
- Rounding remainders for equal/percentage splits are assigned deterministically so every split
  always totals the original expense.
- One currency is configured per group (ISO 4217-style three-letter code). Currency conversion is
  outside the first release.
- Every expense references an active category from its group.

## Group categories

- New groups receive Food, Travel, Accommodation, Shopping, Bills, and Other categories.
- Owners and administrators can create, update, and archive categories.
- Archived categories remain attached to historical expenses.

## Balance rules

- Positive net balance means the group owes that user; negative means that user owes the group.
- Settlements reduce balances but do not alter historical expenses.
- Simplified debts are computed from current net balances and minimize transfers greedily.

## Deferred features

Email invitations, password reset, attachments/receipts, budgets, recurring expenses, income
tracking, multi-currency conversion, an in-app notification inbox, audit history, and social login
are planned follow-ups.
