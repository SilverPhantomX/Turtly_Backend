-- TURTLY | Datos ficticios de la Academia de Artes Musicales UCT
-- Ejecutar todo en Query Tool de turtly_db como postgres, después de Turtly_Database.sql.
-- Solo para desarrollo. Todas las cuentas demo usan qwertyuio.
-- No elimina ni modifica registros existentes. Si ya existe la academia o alguna cuenta demo, aborta.
BEGIN;
SET LOCAL search_path = pg_catalog, public;
DO $$
DECLARE
    cat integer; est integer; admin integer; u1 integer; u2 integer; u3 integer;
    piano integer; teoria integer; auditorio integer; percusion integer;
    estudio integer; ensayo integer;
    ahora timestamptz := now();
    hoy date := (now() AT TIME ZONE 'America/Santiago')::date;
    futuro date; pasado date;
    r record; inicio timestamptz; termino timestamptz;
BEGIN
    IF current_database() <> 'turtly_db' THEN
        RAISE EXCEPTION 'Selecciona turtly_db';
    END IF;
    IF EXISTS (SELECT 1 FROM establecimientos WHERE nombre = 'Academia de Artes Musicales UCT')
       OR EXISTS (SELECT 1 FROM usuarios WHERE correo IN ('secretaria@uct.cl','estudiante1@uct.cl','estudiante2@uct.cl','estudiante3@uct.cl')) THEN
        RAISE EXCEPTION 'Los datos demo ya existen o hay cuentas con esos correos. No se modificara nada.';
    END IF;
    SELECT d::date INTO futuro FROM generate_series(hoy+1, hoy+7, interval '1 day') d WHERE extract(isodow FROM d) <= 5 ORDER BY d LIMIT 1;
    SELECT d::date INTO pasado FROM generate_series(hoy-7, hoy-1, interval '1 day') d WHERE extract(isodow FROM d) <= 5 ORDER BY d DESC LIMIT 1;

    INSERT INTO categorias(nombre, descripcion) VALUES ('Música','Espacios para estudio y ensayo musical') ON CONFLICT (nombre) DO NOTHING;
    SELECT id_categoria INTO cat FROM categorias WHERE nombre='Música' AND activo;
    IF cat IS NULL THEN RAISE EXCEPTION 'La categoria Música existe pero esta inactiva'; END IF;
    INSERT INTO usuarios(nombre,correo,contrasena_hash) VALUES ('Secretaría Academia','secretaria@uct.cl','$argon2id$v=19$m=65536,t=3,p=4$KObaQCOsR0StijjBVfkI5A$iYm4d9C8Jo+4EOpo3NwCk76MSYGsEQqJKTkwSGlEmbY') RETURNING id_usuario INTO admin;
    INSERT INTO usuarios(nombre,correo,contrasena_hash) VALUES ('Estudiante Uno','estudiante1@uct.cl','$argon2id$v=19$m=65536,t=3,p=4$asqUEneoZkompwr/qqGS0w$/1sIj3pDuOupqhI6YctMH9oX8nMWxG0FazMecXL0ud4') RETURNING id_usuario INTO u1;
    INSERT INTO usuarios(nombre,correo,contrasena_hash) VALUES ('Estudiante Dos','estudiante2@uct.cl','$argon2id$v=19$m=65536,t=3,p=4$XEpySnL4CJRZQ9RFoMp6qA$ZokiLrs456VmlcvIKDuzw/KPxgYZEbRE7TqWLtVC/Pg') RETURNING id_usuario INTO u2;
    INSERT INTO usuarios(nombre,correo,contrasena_hash) VALUES ('Estudiante Tres','estudiante3@uct.cl','$argon2id$v=19$m=65536,t=3,p=4$rlOaaJ8rcgzynRoGl9YTIQ$KDd2SK0BBZREo8RGsdBN2XXOMa64vDMSVByMCgVXHmg') RETURNING id_usuario INTO u3;

    INSERT INTO establecimientos(id_categoria,nombre,descripcion,ciudad,region,pais,zona_horaria,correo,activo,publicado)
    VALUES (cat,'Academia de Artes Musicales UCT','Academia de demostración para reservas de salas de música. Datos ficticios.', 'Temuco','La Araucanía','Chile','America/Santiago','secretaria@uct.cl',true,false)
    RETURNING id_establecimiento INTO est;
    INSERT INTO membresias(id_usuario,id_establecimiento,rol) VALUES (admin,est,'propietario');
    INSERT INTO configuracion_establecimiento(id_establecimiento,confirmacion_automatica,permite_cancelacion,horas_limite_cancelacion,anticipacion_minima_minutos,anticipacion_maxima_dias,intervalo_reserva_minutos,requiere_codigo_acceso,requiere_motivo,permite_acompanantes,instrucciones_reserva,modo_asignacion,tiempo_confirmacion_minutos)
    VALUES (est,false,true,2,30,30,60,true,true,true,'Máximo 3 acompañantes (4 personas en total). Motivos: Estudio o Ensayo.','manual',60);
    INSERT INTO recursos(id_establecimiento,nombre,tipo,capacidad) VALUES (est,'Sala de piano','Sala musical',4) RETURNING id_recurso INTO piano;
    INSERT INTO recursos(id_establecimiento,nombre,tipo,capacidad) VALUES (est,'Sala de teoría musical','Sala musical',4) RETURNING id_recurso INTO teoria;
    INSERT INTO recursos(id_establecimiento,nombre,tipo,capacidad) VALUES (est,'Auditorio','Sala musical',4) RETURNING id_recurso INTO auditorio;
    INSERT INTO recursos(id_establecimiento,nombre,tipo,capacidad) VALUES (est,'Sala de percusión','Sala musical',4) RETURNING id_recurso INTO percusion;
    INSERT INTO servicios(id_establecimiento,nombre,descripcion,duracion_minutos,precio,moneda) VALUES (est,'Estudio','Bloque de estudio musical',60,0,'CLP') RETURNING id_servicio INTO estudio;
    INSERT INTO servicios(id_establecimiento,nombre,descripcion,duracion_minutos,precio,moneda) VALUES (est,'Ensayo','Bloque de ensayo musical',60,0,'CLP') RETURNING id_servicio INTO ensayo;
    INSERT INTO recurso_servicio(id_establecimiento,id_recurso,id_servicio)
    SELECT est, rec, serv FROM unnest(ARRAY[piano,teoria,auditorio,percusion]) rec CROSS JOIN unnest(ARRAY[estudio,ensayo]) serv;
    INSERT INTO horarios_recursos(id_recurso,dia_semana,hora_apertura,hora_cierre)
    SELECT rec,dia,time '09:00',time '21:00' FROM unnest(ARRAY[piano,teoria,auditorio,percusion]) rec CROSS JOIN generate_series(1,5) dia;
    UPDATE establecimientos SET publicado=true WHERE id_establecimiento=est;

    -- Reservas futuras y pasadas, sin superposiciones. Fechas relativas a la instalación.
    FOR r IN SELECT * FROM (VALUES
        (u1,piano,estudio,futuro,time '09:00',1,'Estudio','Pendiente'),
        (u2,teoria,estudio,futuro,time '10:00',2,'Estudio','Confirmada'),
        (u3,auditorio,ensayo,futuro,time '11:00',4,'Ensayo','Confirmada'),
        (u1,percusion,ensayo,futuro,time '12:00',3,'Ensayo','Cancelada'),
        (u1,piano,estudio,pasado,time '09:00',1,'Estudio','Finalizada'),
        (u2,percusion,ensayo,pasado,time '10:00',2,'Ensayo','Finalizada'),
        (u3,teoria,estudio,pasado,time '11:00',1,'Estudio','Rechazada'),
        (u2,auditorio,ensayo,pasado,time '12:00',3,'Ensayo','No asistió'),
        (u3,piano,estudio,pasado,time '13:00',1,'Estudio','Expirada')
    ) AS v(usuario,recurso,servicio,dia,hora,personas,motivo,estado)
    LOOP
        inicio := (r.dia + r.hora) AT TIME ZONE 'America/Santiago';
        termino := inicio + interval '1 hour';
        INSERT INTO reservas(id_usuario,id_establecimiento,id_recurso,id_servicio,fecha_inicio,fecha_termino,cantidad_personas,motivo,estado,precio,moneda,codigo_acceso,fecha_registro,fecha_confirmacion,fecha_cancelacion,motivo_cancelacion,fecha_expiracion,fecha_expirada,fecha_ingreso,id_usuario_ingreso)
        VALUES (r.usuario,est,r.recurso,r.servicio,inicio,termino,r.personas,r.motivo,r.estado,0,'CLP',
            CASE WHEN r.estado='Confirmada' THEN upper(substr(replace(gen_random_uuid()::text,'-',''),1,10)) END,
            CASE WHEN r.dia=futuro THEN ahora ELSE inicio-interval '1 day' END,
            CASE WHEN r.estado='Confirmada' THEN ahora WHEN r.estado IN ('Finalizada','No asistió') THEN inicio-interval '23 hours' END,
            CASE WHEN r.estado='Cancelada' THEN ahora END,
            CASE WHEN r.estado='Cancelada' THEN 'Cancelación de ejemplo' END,
            CASE WHEN r.estado='Pendiente' THEN least(ahora+interval '1 hour',inicio) WHEN r.estado='Expirada' THEN inicio-interval '23 hours' END,
            CASE WHEN r.estado='Expirada' THEN inicio-interval '23 hours' END,
            CASE WHEN r.estado='Finalizada' THEN inicio END,
            CASE WHEN r.estado='Finalizada' THEN admin END);
    END LOOP;
    -- Un bloqueo de ejemplo para probar disponibilidad.
    INSERT INTO bloqueos_horarios(id_establecimiento,id_recurso,id_usuario,fecha_inicio,fecha_termino,motivo)
    VALUES (est,percusion,admin,(futuro+time '15:00') AT TIME ZONE 'America/Santiago',(futuro+time '16:00') AT TIME ZONE 'America/Santiago','Mantención de instrumentos');
END $$;
COMMIT;

-- Comprobación de los datos cargados.
SELECT e.nombre, r.nombre AS sala, r.capacidad
FROM public.establecimientos e JOIN public.recursos r USING(id_establecimiento)
WHERE e.nombre='Academia de Artes Musicales UCT' ORDER BY r.id_recurso;
