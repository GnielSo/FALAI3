CREATE DATABASE IF NOT EXISTS falai
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE falai;

CREATE TABLE IF NOT EXISTS usuarios (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    nome VARCHAR(120) NOT NULL,
    email VARCHAR(254) NOT NULL,
    senha_hash VARCHAR(255) NOT NULL,
    tipo ENUM('usuario', 'admin') NOT NULL DEFAULT 'usuario',
    data_criacao TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_usuarios_email (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS denuncias (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    protocolo VARCHAR(40) NOT NULL,
    titulo VARCHAR(150) NOT NULL,
    descricao VARCHAR(700) NOT NULL,
    categoria VARCHAR(80) NOT NULL,
    gravidade ENUM('Baixa', 'Média', 'Crítica') NOT NULL DEFAULT 'Média',
    bairro VARCHAR(120) NOT NULL,
    endereco VARCHAR(255) NULL,
    status ENUM(
        'Registrado',
        'Validado',
        'Em Atendimento',
        'Resolvido'
    ) NOT NULL DEFAULT 'Registrado',
    latitude DECIMAL(10, 7) NULL,
    longitude DECIMAL(10, 7) NULL,
    usuario_id BIGINT UNSIGNED NULL,
    foto MEDIUMBLOB NULL,
    foto_tipo VARCHAR(30) NULL,
    data_criacao TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_denuncias_protocolo (protocolo),
    KEY ix_denuncias_data_criacao (data_criacao),
    KEY ix_denuncias_status (status),
    KEY ix_denuncias_usuario_data (usuario_id, data_criacao),
    CONSTRAINT fk_denuncias_usuario
        FOREIGN KEY (usuario_id) REFERENCES usuarios (id)
        ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
