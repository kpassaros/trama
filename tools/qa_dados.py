"""Recalcula, em SQLite, os resultados que o roteiro e as aulas prometem para os dados de prática."""
from pathlib import Path
import csv,sqlite3
D=Path(__file__).resolve().parents[1]/'content/data'
c=sqlite3.connect(':memory:')
def load(name,table):
    rows=list(csv.reader((D/name).open(encoding='utf-8')));head=rows[0]
    c.execute(f'CREATE TABLE {table} ({",".join(head)})')
    c.executemany(f'INSERT INTO {table} VALUES ({",".join("?"*len(head))})',rows[1:]);return len(rows)-1
def q(sql): return c.execute(sql).fetchall()
def eq(label,got,want): assert got==want,f'{label}: esperado {want}, obtido {got}'
eq('linhas',[load('pedidos.csv','bruto'),load('clientes.csv','clientes'),load('itens.csv','itens'),load('pedidos-parte1.csv','p1'),load('pedidos-parte2.csv','p2')],[12,5,17,7,5])
eq('partes = arquivo completo',q('SELECT * FROM p1 UNION ALL SELECT * FROM p2'),q('SELECT * FROM bruto'))
c.execute('CREATE VIEW pedidos AS SELECT DISTINCT * FROM bruto')
paid="status='paid'"
eq('únicos',q('SELECT COUNT(*),COUNT(DISTINCT order_id) FROM pedidos'),[(11,11)])
eq('com repetição',q(f'SELECT SUM(total_amount) FROM bruto WHERE {paid}'),[(1880,)])
eq('receita',q(f'SELECT SUM(total_amount),COUNT(*),ROUND(AVG(total_amount),2) FROM pedidos WHERE {paid}'),[(1670,7,238.57)])
eq('por mês',q(f'SELECT substr(order_date,1,7),SUM(total_amount) FROM pedidos WHERE {paid} GROUP BY 1 ORDER BY 1'),[('2026-01',650),('2026-02',470),('2026-03',550)])
eq('por cidade',q(f"SELECT COALESCE(city,'Sem cadastro'),COUNT(*),SUM(total_amount),ROUND(AVG(total_amount),2) FROM pedidos LEFT JOIN clientes USING(customer_id) WHERE {paid} GROUP BY 1 ORDER BY 1"),[('Curitiba',3,1100,366.67),('Recife',3,480,160),('Sem cadastro',1,90,90)])
eq('pendências',q("SELECT order_id FROM pedidos WHERE status='' OR customer_id NOT IN (SELECT customer_id FROM clientes) ORDER BY 1"),[('107',),('108',)])
eq('join multiplica',q(f'SELECT SUM(total_amount) FROM pedidos JOIN itens USING(order_id) WHERE {paid}'),[(2630,)])
eq('itens fecham com pedidos',q('SELECT order_id FROM pedidos JOIN (SELECT order_id,SUM(quantity*unit_price) t FROM itens GROUP BY 1) USING(order_id) WHERE t<>CAST(total_amount AS REAL)'),[])
eq('faixa BigQuery',q('SELECT SUM(total_amount) FROM pedidos WHERE CAST(order_id AS INT)>=110'),[(520,)])
eq('cliente C01 pago',q(f"SELECT GROUP_CONCAT(order_id),SUM(total_amount) FROM pedidos WHERE customer_id='C01' AND {paid}"),[('101,109',360)])
eq('cliente sem pedidos',q("SELECT COUNT(*) FROM pedidos WHERE customer_id='C04'"),[(0,)])
print('Dados de prática: resultados do roteiro conferidos.')
