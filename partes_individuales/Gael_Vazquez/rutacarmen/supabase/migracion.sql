-- RutaCarmen · Esquema para Supabase (PostgreSQL)
-- La API crea estas tablas automáticamente al iniciar (SQLAlchemy). Este script sirve para
-- crearlas desde el editor SQL de Supabase y, sobre todo, para activar la seguridad por filas
-- (RLS): la API se conecta con el rol "postgres" (que no está sujeto a RLS) y es el único punto
-- de escritura; cualquier acceso directo con la clave pública "anon" queda limitado a lectura
-- de información publicada.

create table if not exists usuarios (
  id serial primary key,
  correo varchar(120) unique not null,
  nombre varchar(120) not null,
  clave_hash varchar(200) not null,
  perfil varchar(20) not null default 'ciudadano' check (perfil in ('ciudadano','planeador','administrador')),
  creado timestamptz default now()
);

create table if not exists puntos_demanda (
  id serial primary key,
  nombre varchar(120) not null,
  tipo varchar(30) not null default 'colonia',
  lat double precision not null check (lat between 18.55 and 18.75),
  lon double precision not null check (lon between -91.95 and -91.70),
  peso double precision not null default 1 check (peso > 0),
  fuente varchar(200) default '',
  activo boolean default true
);

create table if not exists rutas_actuales (
  id serial primary key,
  nombre varchar(120) unique not null,
  puntos json not null,
  aristas json not null,
  fuente varchar(200) default '',
  creado timestamptz default now()
);

create table if not exists escenarios (
  id serial primary key,
  nombre varchar(120) not null,
  modo varchar(20) not null,
  parametros json not null,
  estado varchar(20) not null default 'pendiente',
  avance double precision default 0,
  mensaje text default '',
  publicado boolean default false,
  creado_por integer references usuarios(id),
  creado timestamptz default now(),
  iteraciones integer default 0,
  convergio boolean default false,
  reparada boolean default false,
  segundos double precision default 0,
  nodos_demanda json, puntos json, aristas json, conductividad json, convergencia json
);

create table if not exists iteraciones_escenario (
  id serial primary key,
  escenario_id integer references escenarios(id) on delete cascade,
  iteracion integer not null,
  conductividad json not null
);
create index if not exists ix_iter_escenario on iteraciones_escenario(escenario_id);

create table if not exists indicadores_escenario (
  escenario_id integer primary key references escenarios(id) on delete cascade,
  longitud_km double precision, distancia_media_km double precision, tolerancia_fallas double precision,
  cobertura_pct double precision, costo_relativo double precision, eficiencia_relativa double precision,
  num_aristas integer
);

create table if not exists fallas_simuladas (
  id serial primary key,
  escenario_id integer references escenarios(id) on delete cascade,
  descripcion varchar(200) default '',
  aristas_cerradas json not null,
  resultado json not null,
  creado timestamptz default now()
);

create table if not exists opiniones (
  id serial primary key,
  escenario_id integer references escenarios(id) on delete cascade,
  usuario_id integer references usuarios(id),
  valoracion integer check (valoracion between 1 and 5),
  texto text not null,
  creado timestamptz default now()
);

-- ---------------------------------------------------------------- RLS
alter table usuarios              enable row level security;
alter table puntos_demanda        enable row level security;
alter table rutas_actuales        enable row level security;
alter table escenarios            enable row level security;
alter table iteraciones_escenario enable row level security;
alter table indicadores_escenario enable row level security;
alter table fallas_simuladas      enable row level security;
alter table opiniones             enable row level security;

-- usuarios: sin políticas = nadie con la clave pública puede leer ni escribir (ni correos ni hashes)

create policy "puntos activos visibles" on puntos_demanda for select using (activo);
create policy "rutas visibles" on rutas_actuales for select using (true);
create policy "escenarios publicados visibles" on escenarios for select using (publicado);
create policy "iteraciones de escenarios publicados" on iteraciones_escenario for select
  using (exists (select 1 from escenarios e where e.id = escenario_id and e.publicado));
create policy "indicadores de escenarios publicados" on indicadores_escenario for select
  using (exists (select 1 from escenarios e where e.id = escenario_id and e.publicado));
create policy "fallas de escenarios publicados" on fallas_simuladas for select
  using (exists (select 1 from escenarios e where e.id = escenario_id and e.publicado));
create policy "opiniones de escenarios publicados" on opiniones for select
  using (exists (select 1 from escenarios e where e.id = escenario_id and e.publicado));
-- No se definen políticas de insert/update/delete: toda escritura pasa por la API.
