-- TURTLY: estructura de la base de datos para desarrollo local.
-- Ejecutar TODO en Query Tool de turtly_db, conectado como postgres.
-- Antes, crear la base y el rol turtly_backend siguiendo LEEME.txt.
-- Solo para una base nueva. No elimina tablas ni datos existentes.

BEGIN;
SET LOCAL search_path = pg_catalog, public;

DO $$
BEGIN
    IF current_database() <> 'turtly_db' THEN
        RAISE EXCEPTION 'Selecciona la base turtly_db antes de ejecutar este archivo';
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'turtly_backend') THEN
        RAISE EXCEPTION 'Primero crea el rol turtly_backend siguiendo LEEME.txt';
    END IF;
END;
$$;

CREATE EXTENSION IF NOT EXISTS btree_gist WITH SCHEMA public;


--
-- Name: EXTENSION btree_gist; Type: COMMENT; Schema: -; Owner: -
--

COMMENT ON EXTENSION btree_gist IS 'support for indexing common datatypes in GiST';






--
-- Name: bloqueos_horarios; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.bloqueos_horarios (
    id_bloqueo integer NOT NULL,
    id_establecimiento integer NOT NULL,
    id_recurso integer,
    id_usuario integer NOT NULL,
    fecha_inicio timestamp with time zone NOT NULL,
    fecha_termino timestamp with time zone NOT NULL,
    motivo text,
    activo boolean DEFAULT true NOT NULL,
    fecha_registro timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT bloqueos_horarios_check CHECK ((fecha_termino > fecha_inicio))
);


--
-- Name: bloqueos_horarios_id_bloqueo_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.bloqueos_horarios ALTER COLUMN id_bloqueo ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.bloqueos_horarios_id_bloqueo_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: categorias; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.categorias (
    id_categoria integer NOT NULL,
    nombre character varying(100) NOT NULL,
    descripcion text,
    activo boolean DEFAULT true NOT NULL
);


--
-- Name: categorias_id_categoria_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.categorias ALTER COLUMN id_categoria ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.categorias_id_categoria_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: configuracion_establecimiento; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.configuracion_establecimiento (
    id_establecimiento integer NOT NULL,
    confirmacion_automatica boolean DEFAULT false NOT NULL,
    permite_cancelacion boolean DEFAULT true NOT NULL,
    horas_limite_cancelacion integer DEFAULT 2 NOT NULL,
    anticipacion_minima_minutos integer DEFAULT 30 CONSTRAINT configuracion_establecimien_anticipacion_minima_minuto_not_null NOT NULL,
    anticipacion_maxima_dias integer DEFAULT 30 NOT NULL,
    intervalo_reserva_minutos integer DEFAULT 30 CONSTRAINT configuracion_establecimient_intervalo_reserva_minutos_not_null NOT NULL,
    requiere_codigo_acceso boolean DEFAULT false NOT NULL,
    requiere_motivo boolean DEFAULT false NOT NULL,
    permite_acompanantes boolean DEFAULT true NOT NULL,
    max_reservas_activas integer,
    instrucciones_reserva text,
    modo_asignacion character varying(20) DEFAULT 'manual'::character varying NOT NULL,
    tiempo_confirmacion_minutos integer DEFAULT 60 CONSTRAINT configuracion_establecimien_tiempo_confirmacion_minuto_not_null NOT NULL,
    CONSTRAINT configuracion_establecimiento_anticipacion_maxima_dias_check CHECK ((anticipacion_maxima_dias > 0)),
    CONSTRAINT configuracion_establecimiento_anticipacion_minima_minutos_check CHECK ((anticipacion_minima_minutos >= 0)),
    CONSTRAINT configuracion_establecimiento_horas_limite_cancelacion_check CHECK ((horas_limite_cancelacion >= 0)),
    CONSTRAINT configuracion_establecimiento_intervalo_reserva_minutos_check CHECK ((intervalo_reserva_minutos > 0)),
    CONSTRAINT configuracion_establecimiento_max_reservas_activas_check CHECK ((max_reservas_activas > 0)),
    CONSTRAINT configuracion_establecimiento_modo_asignacion_check CHECK (((modo_asignacion)::text = ANY ((ARRAY['manual'::character varying, 'automatica'::character varying])::text[]))),
    CONSTRAINT tiempo_confirmacion_valido CHECK (((tiempo_confirmacion_minutos >= 1) AND (tiempo_confirmacion_minutos <= 10080)))
);


--
-- Name: establecimientos; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.establecimientos (
    id_establecimiento integer NOT NULL,
    id_categoria integer NOT NULL,
    nombre character varying(150) NOT NULL,
    descripcion text,
    direccion character varying(255),
    ciudad character varying(100),
    region character varying(100),
    pais character varying(100) DEFAULT 'Chile'::character varying,
    latitud numeric(9,6),
    longitud numeric(9,6),
    telefono character varying(30),
    correo character varying(255),
    zona_horaria character varying(100) DEFAULT 'America/Santiago'::character varying NOT NULL,
    logo_url text,
    activo boolean DEFAULT true NOT NULL,
    publicado boolean DEFAULT false NOT NULL,
    fecha_registro timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL
);


--
-- Name: establecimientos_id_establecimiento_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.establecimientos ALTER COLUMN id_establecimiento ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.establecimientos_id_establecimiento_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: eventos_auditoria; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.eventos_auditoria (
    id_evento uuid NOT NULL,
    id_usuario integer,
    id_establecimiento integer,
    accion character varying(100) NOT NULL,
    entidad character varying(50) NOT NULL,
    id_entidad character varying(100),
    detalles jsonb NOT NULL,
    request_id uuid,
    fecha_evento timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: horarios_recursos; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.horarios_recursos (
    id_horario integer NOT NULL,
    id_recurso integer NOT NULL,
    dia_semana smallint NOT NULL,
    hora_apertura time without time zone NOT NULL,
    hora_cierre time without time zone NOT NULL,
    activo boolean DEFAULT true NOT NULL,
    CONSTRAINT horarios_recursos_check CHECK ((hora_cierre > hora_apertura)),
    CONSTRAINT horarios_recursos_dia_semana_check CHECK (((dia_semana >= 1) AND (dia_semana <= 7)))
);


--
-- Name: horarios_recursos_id_horario_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.horarios_recursos ALTER COLUMN id_horario ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.horarios_recursos_id_horario_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: imagenes_establecimientos; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.imagenes_establecimientos (
    id_imagen integer NOT NULL,
    id_establecimiento integer NOT NULL,
    imagen_url text NOT NULL,
    descripcion character varying(255),
    orden integer DEFAULT 0 NOT NULL,
    es_portada boolean DEFAULT false NOT NULL,
    activo boolean DEFAULT true NOT NULL,
    fecha_registro timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT imagenes_establecimientos_orden_check CHECK ((orden >= 0))
);


--
-- Name: imagenes_establecimientos_id_imagen_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.imagenes_establecimientos ALTER COLUMN id_imagen ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.imagenes_establecimientos_id_imagen_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: membresias; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.membresias (
    id_membresia integer NOT NULL,
    id_usuario integer NOT NULL,
    id_establecimiento integer NOT NULL,
    rol character varying(30) NOT NULL,
    activo boolean DEFAULT true NOT NULL,
    fecha_registro timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT rol_valido CHECK (((rol)::text = ANY ((ARRAY['propietario'::character varying, 'administrador'::character varying, 'trabajador'::character varying])::text[])))
);


--
-- Name: membresias_id_membresia_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.membresias ALTER COLUMN id_membresia ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.membresias_id_membresia_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: recurso_servicio; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.recurso_servicio (
    id_establecimiento integer NOT NULL,
    id_recurso integer NOT NULL,
    id_servicio integer NOT NULL,
    activo boolean DEFAULT true NOT NULL
);


--
-- Name: recursos; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.recursos (
    id_recurso integer NOT NULL,
    id_establecimiento integer NOT NULL,
    nombre character varying(150) NOT NULL,
    tipo character varying(100) NOT NULL,
    descripcion text,
    capacidad integer DEFAULT 1 NOT NULL,
    imagen_url text,
    activo boolean DEFAULT true NOT NULL,
    fecha_registro timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT recursos_capacidad_check CHECK ((capacidad > 0))
);


--
-- Name: recursos_id_recurso_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.recursos ALTER COLUMN id_recurso ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.recursos_id_recurso_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: refresh_tokens; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.refresh_tokens (
    id_refresh_token uuid NOT NULL,
    id_sesion uuid NOT NULL,
    token_hash character varying(64) NOT NULL,
    fecha_creacion timestamp with time zone DEFAULT now() NOT NULL,
    fecha_utilizacion timestamp with time zone,
    fecha_expiracion timestamp with time zone NOT NULL,
    CONSTRAINT refresh_expiracion_valida CHECK ((fecha_expiracion > fecha_creacion))
);


--
-- Name: reservas; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.reservas (
    id_reserva integer NOT NULL,
    id_usuario integer NOT NULL,
    id_establecimiento integer NOT NULL,
    id_recurso integer NOT NULL,
    id_servicio integer NOT NULL,
    fecha_inicio timestamp with time zone NOT NULL,
    fecha_termino timestamp with time zone NOT NULL,
    cantidad_personas integer DEFAULT 1 NOT NULL,
    motivo text,
    observaciones text,
    estado character varying(30) DEFAULT 'Pendiente'::character varying NOT NULL,
    precio numeric(12,2) DEFAULT 0 NOT NULL,
    moneda character(3) DEFAULT 'CLP'::bpchar NOT NULL,
    codigo_acceso character varying(20),
    fecha_registro timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    fecha_confirmacion timestamp with time zone,
    fecha_cancelacion timestamp with time zone,
    motivo_cancelacion text,
    fecha_expiracion timestamp with time zone,
    fecha_expirada timestamp with time zone,
    fecha_ingreso timestamp with time zone,
    id_usuario_ingreso integer,
    CONSTRAINT ck_reservas_ingreso_completo CHECK (((fecha_ingreso IS NULL) = (id_usuario_ingreso IS NULL))),
    CONSTRAINT reservas_cantidad_personas_check CHECK ((cantidad_personas > 0)),
    CONSTRAINT reservas_check CHECK ((fecha_termino > fecha_inicio)),
    CONSTRAINT reservas_estado_check CHECK (((estado)::text = ANY ((ARRAY['Pendiente'::character varying, 'Confirmada'::character varying, 'Cancelada'::character varying, 'Finalizada'::character varying, 'Rechazada'::character varying, 'No asistió'::character varying, 'Expirada'::character varying])::text[]))),
    CONSTRAINT reservas_precio_check CHECK ((precio >= (0)::numeric))
);


--
-- Name: reservas_id_reserva_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.reservas ALTER COLUMN id_reserva ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.reservas_id_reserva_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: servicios; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.servicios (
    id_servicio integer NOT NULL,
    id_establecimiento integer NOT NULL,
    nombre character varying(150) NOT NULL,
    descripcion text,
    duracion_minutos integer DEFAULT 60 NOT NULL,
    precio numeric(12,2) DEFAULT 0 NOT NULL,
    moneda character(3) DEFAULT 'CLP'::bpchar NOT NULL,
    activo boolean DEFAULT true NOT NULL,
    fecha_registro timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT servicios_duracion_minutos_check CHECK ((duracion_minutos > 0)),
    CONSTRAINT servicios_precio_check CHECK ((precio >= (0)::numeric))
);


--
-- Name: servicios_id_servicio_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.servicios ALTER COLUMN id_servicio ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.servicios_id_servicio_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: sesiones; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.sesiones (
    id_sesion uuid NOT NULL,
    id_usuario integer NOT NULL,
    dispositivo character varying(200),
    fecha_creacion timestamp with time zone DEFAULT now() NOT NULL,
    fecha_expiracion timestamp with time zone NOT NULL,
    fecha_revocacion timestamp with time zone,
    CONSTRAINT sesion_expiracion_valida CHECK ((fecha_expiracion > fecha_creacion))
);


--
-- Name: usuarios; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.usuarios (
    id_usuario integer NOT NULL,
    nombre character varying(100) NOT NULL,
    correo character varying(255) NOT NULL,
    contrasena_hash text NOT NULL,
    activo boolean DEFAULT true NOT NULL,
    fecha_registro timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL
);


--
-- Name: usuarios_id_usuario_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.usuarios ALTER COLUMN id_usuario ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.usuarios_id_usuario_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: bloqueos_horarios bloqueos_horarios_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.bloqueos_horarios
    ADD CONSTRAINT bloqueos_horarios_pkey PRIMARY KEY (id_bloqueo);


--
-- Name: categorias categorias_nombre_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.categorias
    ADD CONSTRAINT categorias_nombre_key UNIQUE (nombre);


--
-- Name: categorias categorias_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.categorias
    ADD CONSTRAINT categorias_pkey PRIMARY KEY (id_categoria);


--
-- Name: configuracion_establecimiento configuracion_establecimiento_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.configuracion_establecimiento
    ADD CONSTRAINT configuracion_establecimiento_pkey PRIMARY KEY (id_establecimiento);


--
-- Name: establecimientos establecimientos_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.establecimientos
    ADD CONSTRAINT establecimientos_pkey PRIMARY KEY (id_establecimiento);


--
-- Name: eventos_auditoria eventos_auditoria_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.eventos_auditoria
    ADD CONSTRAINT eventos_auditoria_pkey PRIMARY KEY (id_evento);


--
-- Name: reservas evitar_reservas_superpuestas; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reservas
    ADD CONSTRAINT evitar_reservas_superpuestas EXCLUDE USING gist (id_recurso WITH =, tstzrange(fecha_inicio, fecha_termino, '[)'::text) WITH &&) WHERE (((estado)::text = ANY ((ARRAY['Pendiente'::character varying, 'Confirmada'::character varying])::text[])));


--
-- Name: horarios_recursos horarios_recursos_id_recurso_dia_semana_hora_apertura_hora__key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.horarios_recursos
    ADD CONSTRAINT horarios_recursos_id_recurso_dia_semana_hora_apertura_hora__key UNIQUE (id_recurso, dia_semana, hora_apertura, hora_cierre);


--
-- Name: horarios_recursos horarios_recursos_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.horarios_recursos
    ADD CONSTRAINT horarios_recursos_pkey PRIMARY KEY (id_horario);


--
-- Name: imagenes_establecimientos imagenes_establecimientos_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.imagenes_establecimientos
    ADD CONSTRAINT imagenes_establecimientos_pkey PRIMARY KEY (id_imagen);


--
-- Name: membresias membresia_unica; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.membresias
    ADD CONSTRAINT membresia_unica UNIQUE (id_usuario, id_establecimiento);


--
-- Name: membresias membresias_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.membresias
    ADD CONSTRAINT membresias_pkey PRIMARY KEY (id_membresia);


--
-- Name: recursos recurso_establecimiento_unico; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.recursos
    ADD CONSTRAINT recurso_establecimiento_unico UNIQUE (id_establecimiento, id_recurso);


--
-- Name: recurso_servicio recurso_servicio_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.recurso_servicio
    ADD CONSTRAINT recurso_servicio_pkey PRIMARY KEY (id_recurso, id_servicio);


--
-- Name: recursos recursos_id_establecimiento_nombre_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.recursos
    ADD CONSTRAINT recursos_id_establecimiento_nombre_key UNIQUE (id_establecimiento, nombre);


--
-- Name: recursos recursos_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.recursos
    ADD CONSTRAINT recursos_pkey PRIMARY KEY (id_recurso);


--
-- Name: refresh_tokens refresh_tokens_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.refresh_tokens
    ADD CONSTRAINT refresh_tokens_pkey PRIMARY KEY (id_refresh_token);


--
-- Name: refresh_tokens refresh_tokens_token_hash_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.refresh_tokens
    ADD CONSTRAINT refresh_tokens_token_hash_key UNIQUE (token_hash);


--
-- Name: reservas reservas_codigo_acceso_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reservas
    ADD CONSTRAINT reservas_codigo_acceso_key UNIQUE (codigo_acceso);


--
-- Name: reservas reservas_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reservas
    ADD CONSTRAINT reservas_pkey PRIMARY KEY (id_reserva);


--
-- Name: servicios servicios_id_establecimiento_id_servicio_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.servicios
    ADD CONSTRAINT servicios_id_establecimiento_id_servicio_key UNIQUE (id_establecimiento, id_servicio);


--
-- Name: servicios servicios_id_establecimiento_nombre_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.servicios
    ADD CONSTRAINT servicios_id_establecimiento_nombre_key UNIQUE (id_establecimiento, nombre);


--
-- Name: servicios servicios_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.servicios
    ADD CONSTRAINT servicios_pkey PRIMARY KEY (id_servicio);


--
-- Name: sesiones sesiones_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.sesiones
    ADD CONSTRAINT sesiones_pkey PRIMARY KEY (id_sesion);


--
-- Name: usuarios usuarios_correo_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.usuarios
    ADD CONSTRAINT usuarios_correo_key UNIQUE (correo);


--
-- Name: usuarios usuarios_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.usuarios
    ADD CONSTRAINT usuarios_pkey PRIMARY KEY (id_usuario);


--
-- Name: ix_auditoria_entidad; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_auditoria_entidad ON public.eventos_auditoria USING btree (entidad, id_entidad);


--
-- Name: ix_auditoria_establecimiento_fecha; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_auditoria_establecimiento_fecha ON public.eventos_auditoria USING btree (id_establecimiento, fecha_evento);


--
-- Name: ix_auditoria_usuario_fecha; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_auditoria_usuario_fecha ON public.eventos_auditoria USING btree (id_usuario, fecha_evento);


--
-- Name: ix_eventos_auditoria_accion; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_eventos_auditoria_accion ON public.eventos_auditoria USING btree (accion);


--
-- Name: ix_eventos_auditoria_request_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_eventos_auditoria_request_id ON public.eventos_auditoria USING btree (request_id);


--
-- Name: ix_refresh_tokens_fecha_expiracion; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_refresh_tokens_fecha_expiracion ON public.refresh_tokens USING btree (fecha_expiracion);


--
-- Name: ix_refresh_tokens_id_sesion; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_refresh_tokens_id_sesion ON public.refresh_tokens USING btree (id_sesion);


--
-- Name: ix_reservas_pendientes_expiracion; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_reservas_pendientes_expiracion ON public.reservas USING btree (fecha_expiracion) WHERE ((estado)::text = 'Pendiente'::text);


--
-- Name: ix_sesiones_fecha_expiracion; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_sesiones_fecha_expiracion ON public.sesiones USING btree (fecha_expiracion);


--
-- Name: ix_sesiones_id_usuario; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_sesiones_id_usuario ON public.sesiones USING btree (id_usuario);


--
-- Name: portada_unica_establecimiento; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX portada_unica_establecimiento ON public.imagenes_establecimientos USING btree (id_establecimiento) WHERE ((es_portada = true) AND (activo = true));


--
-- Name: refresh_token_vigente_unico; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX refresh_token_vigente_unico ON public.refresh_tokens USING btree (id_sesion) WHERE (fecha_utilizacion IS NULL);


--
-- Name: bloqueos_horarios bloqueos_horarios_id_establecimiento_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.bloqueos_horarios
    ADD CONSTRAINT bloqueos_horarios_id_establecimiento_fkey FOREIGN KEY (id_establecimiento) REFERENCES public.establecimientos(id_establecimiento);


--
-- Name: bloqueos_horarios bloqueos_horarios_id_establecimiento_id_recurso_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.bloqueos_horarios
    ADD CONSTRAINT bloqueos_horarios_id_establecimiento_id_recurso_fkey FOREIGN KEY (id_establecimiento, id_recurso) REFERENCES public.recursos(id_establecimiento, id_recurso);


--
-- Name: bloqueos_horarios bloqueos_horarios_id_usuario_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.bloqueos_horarios
    ADD CONSTRAINT bloqueos_horarios_id_usuario_fkey FOREIGN KEY (id_usuario) REFERENCES public.usuarios(id_usuario);


--
-- Name: configuracion_establecimiento configuracion_establecimiento_id_establecimiento_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.configuracion_establecimiento
    ADD CONSTRAINT configuracion_establecimiento_id_establecimiento_fkey FOREIGN KEY (id_establecimiento) REFERENCES public.establecimientos(id_establecimiento);


--
-- Name: establecimientos establecimientos_id_categoria_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.establecimientos
    ADD CONSTRAINT establecimientos_id_categoria_fkey FOREIGN KEY (id_categoria) REFERENCES public.categorias(id_categoria);


--
-- Name: eventos_auditoria eventos_auditoria_id_establecimiento_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.eventos_auditoria
    ADD CONSTRAINT eventos_auditoria_id_establecimiento_fkey FOREIGN KEY (id_establecimiento) REFERENCES public.establecimientos(id_establecimiento) ON DELETE SET NULL;


--
-- Name: eventos_auditoria eventos_auditoria_id_usuario_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.eventos_auditoria
    ADD CONSTRAINT eventos_auditoria_id_usuario_fkey FOREIGN KEY (id_usuario) REFERENCES public.usuarios(id_usuario) ON DELETE SET NULL;


--
-- Name: reservas fk_reservas_usuario_ingreso; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reservas
    ADD CONSTRAINT fk_reservas_usuario_ingreso FOREIGN KEY (id_usuario_ingreso) REFERENCES public.usuarios(id_usuario);


--
-- Name: horarios_recursos horarios_recursos_id_recurso_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.horarios_recursos
    ADD CONSTRAINT horarios_recursos_id_recurso_fkey FOREIGN KEY (id_recurso) REFERENCES public.recursos(id_recurso);


--
-- Name: imagenes_establecimientos imagenes_establecimientos_id_establecimiento_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.imagenes_establecimientos
    ADD CONSTRAINT imagenes_establecimientos_id_establecimiento_fkey FOREIGN KEY (id_establecimiento) REFERENCES public.establecimientos(id_establecimiento);


--
-- Name: membresias membresias_id_establecimiento_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.membresias
    ADD CONSTRAINT membresias_id_establecimiento_fkey FOREIGN KEY (id_establecimiento) REFERENCES public.establecimientos(id_establecimiento);


--
-- Name: membresias membresias_id_usuario_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.membresias
    ADD CONSTRAINT membresias_id_usuario_fkey FOREIGN KEY (id_usuario) REFERENCES public.usuarios(id_usuario);


--
-- Name: recurso_servicio recurso_servicio_id_establecimiento_id_recurso_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.recurso_servicio
    ADD CONSTRAINT recurso_servicio_id_establecimiento_id_recurso_fkey FOREIGN KEY (id_establecimiento, id_recurso) REFERENCES public.recursos(id_establecimiento, id_recurso);


--
-- Name: recurso_servicio recurso_servicio_id_establecimiento_id_servicio_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.recurso_servicio
    ADD CONSTRAINT recurso_servicio_id_establecimiento_id_servicio_fkey FOREIGN KEY (id_establecimiento, id_servicio) REFERENCES public.servicios(id_establecimiento, id_servicio);


--
-- Name: recursos recursos_id_establecimiento_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.recursos
    ADD CONSTRAINT recursos_id_establecimiento_fkey FOREIGN KEY (id_establecimiento) REFERENCES public.establecimientos(id_establecimiento);


--
-- Name: refresh_tokens refresh_tokens_id_sesion_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.refresh_tokens
    ADD CONSTRAINT refresh_tokens_id_sesion_fkey FOREIGN KEY (id_sesion) REFERENCES public.sesiones(id_sesion) ON DELETE CASCADE;


--
-- Name: reservas reservas_id_establecimiento_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reservas
    ADD CONSTRAINT reservas_id_establecimiento_fkey FOREIGN KEY (id_establecimiento) REFERENCES public.establecimientos(id_establecimiento);


--
-- Name: reservas reservas_id_establecimiento_id_recurso_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reservas
    ADD CONSTRAINT reservas_id_establecimiento_id_recurso_fkey FOREIGN KEY (id_establecimiento, id_recurso) REFERENCES public.recursos(id_establecimiento, id_recurso);


--
-- Name: reservas reservas_id_establecimiento_id_servicio_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reservas
    ADD CONSTRAINT reservas_id_establecimiento_id_servicio_fkey FOREIGN KEY (id_establecimiento, id_servicio) REFERENCES public.servicios(id_establecimiento, id_servicio);


--
-- Name: reservas reservas_id_recurso_id_servicio_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reservas
    ADD CONSTRAINT reservas_id_recurso_id_servicio_fkey FOREIGN KEY (id_recurso, id_servicio) REFERENCES public.recurso_servicio(id_recurso, id_servicio);


--
-- Name: reservas reservas_id_usuario_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reservas
    ADD CONSTRAINT reservas_id_usuario_fkey FOREIGN KEY (id_usuario) REFERENCES public.usuarios(id_usuario);


--
-- Name: servicios servicios_id_establecimiento_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.servicios
    ADD CONSTRAINT servicios_id_establecimiento_fkey FOREIGN KEY (id_establecimiento) REFERENCES public.establecimientos(id_establecimiento);


--
-- Name: sesiones sesiones_id_usuario_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.sesiones
    ADD CONSTRAINT sesiones_id_usuario_fkey FOREIGN KEY (id_usuario) REFERENCES public.usuarios(id_usuario) ON DELETE CASCADE;

-- Permisos de ejecucion del backend (las tablas quedan bajo el propietario administrador).
GRANT CONNECT ON DATABASE turtly_db TO turtly_backend;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO turtly_backend;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO turtly_backend;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO turtly_backend;
REVOKE UPDATE, DELETE ON TABLE public.eventos_auditoria FROM turtly_backend;

COMMIT;

-- Comprobacion: deben aparecer las 15 tablas de Turtly.
SELECT tablename FROM pg_catalog.pg_tables WHERE schemaname = 'public' ORDER BY tablename;
