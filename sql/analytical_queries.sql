-- QUERY 1: Top 5 Companhias com Maior Média de Atraso na Partida por Mês
SELECT 
    c.nome_empresa AS companhia,
    t.ano,
    t.mes,
    COUNT(f.id_voo) AS total_voos,
    ROUND(AVG(f.atraso_partida_minutos), 2) AS media_atraso_minutos
FROM fato_voos f
JOIN dim_companhias c ON f.id_companhia = c.id_companhia
JOIN dim_tempo t ON f.data_partida = t.data
WHERE f.status_voo = 'REALIZADO'
GROUP BY c.nome_empresa, t.ano, t.mes
ORDER BY t.ano, t.mes, media_atraso_minutos DESC
LIMIT 5;

-- QUERY 2: Ranking de Estados (Origem) com Mais Voos Cancelados
SELECT 
    a.estado AS estado_origem,
    COUNT(f.id_voo) AS voos_cancelados
FROM fato_voos f
JOIN dim_aeroportos a ON f.id_aeroporto_origem = a.id_aeroporto
WHERE f.status_voo = 'CANCELADO'
GROUP BY a.estado
ORDER BY voos_cancelados DESC;