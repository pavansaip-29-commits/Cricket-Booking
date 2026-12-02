-- Run this once in Supabase: SQL Editor -> New query -> paste -> Run
create table if not exists bookings (
  id text primary key,
  match_id text not null,
  stand text not null,
  seats text[] not null,
  name text not null,
  phone text not null,
  amount int not null,
  pay_method text,
  created_at timestamptz default now()
);
-- The primary key makes it impossible to book the same seat twice.
create table if not exists booked_seats (
  match_id text, stand text, seat text,
  primary key (match_id, stand, seat)
);
alter table bookings enable row level security;
alter table booked_seats enable row level security;
-- DEMO policies: anyone with the public key can read and add. Real apps need user login.
create policy "read seats" on booked_seats for select using (true);
create policy "add seats" on booked_seats for insert with check (true);
create policy "read bookings" on bookings for select using (true);
create policy "add bookings" on bookings for insert with check (true);
