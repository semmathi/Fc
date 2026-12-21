USE SupplyChainDB;
GO
-- R1: On-time delivery percentage per carrier.
CREATE OR ALTER VIEW dbo.vw_carrier_on_time_delivery AS
SELECT c.id carrier_id,c.name carrier_name,COUNT(s.id) total_shipments,
SUM(CASE WHEN d.delivered_at<=s.eta THEN 1 ELSE 0 END) on_time_shipments,
CAST(100.0*SUM(CASE WHEN d.delivered_at<=s.eta THEN 1 ELSE 0 END)/NULLIF(SUM(CASE WHEN s.status='DELIVERED' THEN 1 ELSE 0 END),0) AS DECIMAL(6,2)) on_time_percentage
FROM dbo.carrier c LEFT JOIN dbo.shipment s ON s.carrier_id=c.id
LEFT JOIN (SELECT shipment_id,MAX(scan_time) delivered_at FROM dbo.scan WHERE event_type='DELIVERED' GROUP BY shipment_id) d ON d.shipment_id=s.id
GROUP BY c.id,c.name;
GO
SELECT carrier_name,total_shipments,on_time_shipments,on_time_percentage FROM dbo.vw_carrier_on_time_delivery ORDER BY carrier_name;
GO
-- R2: Average transit time per route.
SELECT oh.name+' -> '+dh.name route,AVG(CAST(DATEDIFF(MINUTE,s.created_at,d.delivered_at) AS DECIMAL(12,2)))/60.0 average_transit_hours,COUNT(*) delivered_shipments
FROM dbo.shipment s JOIN dbo.hub oh ON oh.id=s.origin_hub_id JOIN dbo.hub dh ON dh.id=s.destination_hub_id
JOIN (SELECT shipment_id,MAX(scan_time) delivered_at FROM dbo.scan WHERE event_type='DELIVERED' GROUP BY shipment_id) d ON d.shipment_id=s.id
GROUP BY oh.name,dh.name ORDER BY route;
GO
-- R3: Exception cases by type.
SELECT exception_type,COUNT(*) total_cases,SUM(CASE WHEN status='OPEN' THEN 1 ELSE 0 END) open_cases,SUM(CASE WHEN status='RESOLVED' THEN 1 ELSE 0 END) resolved_cases
FROM dbo.exception_case GROUP BY exception_type ORDER BY exception_type;
GO
