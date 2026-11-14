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

INSERT IGNORE INTO denuncias (
    protocolo,
    titulo,
    descricao,
    categoria,
    gravidade,
    bairro,
    endereco,
    status,
    latitude,
    longitude
) VALUES
(
    'FAL-DEMO-0001',
    'Buraco próximo à parada',
    'Buraco grande na pista, próximo ao ponto de ônibus.',
    'Buraco na via',
    'Crítica',
    'Cidade Nova',
    'Av. Noel Nutels',
    'Em Atendimento',
    -3.0506000,
    -59.9600000
),
(
    'FAL-DEMO-0002',
    'Poste sem iluminação',
    'Lâmpada apagada em trecho movimentado da rua.',
    'Iluminação pública',
    'Média',
    'Compensa',
    'Rua da Prosperidade',
    'Validado',
    -3.1105000,
    -60.0505000
),
(
    'FAL-DEMO-0003',
    'Acúmulo de água na via',
    'Água acumulada após chuva indica possível problema de drenagem.',
    'Saneamento',
    'Crítica',
    'Alvorada',
    'Próximo à praça do bairro',
    'Registrado',
    -3.0850000,
    -60.0300000
),
(
    'FAL-DEMO-0004',
    'Resíduos na calçada',
    'Há resíduos acumulados na calçada, dificultando a passagem.',
    'Limpeza urbana',
    'Baixa',
    'Centro',
    'Rua dos Andradas',
    'Resolvido',
    -3.1300000,
    -60.0230000
),
(
    'FAL-DEMO-0005',
    'Desnível na pista',
    'Desnível próximo ao cruzamento pode causar acidentes.',
    'Buraco na via',
    'Média',
    'Japiim',
    'Av. Rodrigo Otávio',
    'Em Atendimento',
    -3.1050000,
    -59.9900000
),
(
    'FAL-DEMO-0006',
    'Iluminação fraca',
    'Poste com iluminação insuficiente na via.',
    'Iluminação pública',
    'Baixa',
    'Educandos',
    'Rua Inocêncio de Araújo',
    'Registrado',
    -3.1400000,
    -60.0100000
);
