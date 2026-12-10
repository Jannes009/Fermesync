SET NOCOUNT ON;
SET XACT_ABORT ON;
GO

BEGIN TRY
    BEGIN TRANSACTION;
    IF OBJECT_ID(N'[mkt].[ZZDeliveryNoteHeader]', N'U') IS NOT NULL
       AND OBJECT_ID(N'[mkt].[DeliveryNoteHeader]', N'U') IS NULL
        EXEC sys.sp_rename N'[mkt].[ZZDeliveryNoteHeader]', N'DeliveryNoteHeader', N'OBJECT';
    ELSE IF OBJECT_ID(N'[mkt].[ZZDeliveryNoteHeader]', N'U') IS NOT NULL
            AND OBJECT_ID(N'[mkt].[DeliveryNoteHeader]', N'U') IS NOT NULL
        THROW 50001, 'Unexpected state: both legacy and new table names exist for ZZDeliveryNoteHeader/DeliveryNoteHeader.', 1;
    ELSE IF OBJECT_ID(N'[mkt].[DeliveryNoteHeader]', N'U') IS NULL
        THROW 50002, 'Unexpected state: neither legacy nor new table exists for ZZDeliveryNoteHeader/DeliveryNoteHeader.', 1;
    IF OBJECT_ID(N'[mkt].[ZZDeliveryNoteLines]', N'U') IS NOT NULL
       AND OBJECT_ID(N'[mkt].[DeliveryNoteLines]', N'U') IS NULL
        EXEC sys.sp_rename N'[mkt].[ZZDeliveryNoteLines]', N'DeliveryNoteLines', N'OBJECT';
    ELSE IF OBJECT_ID(N'[mkt].[ZZDeliveryNoteLines]', N'U') IS NOT NULL
            AND OBJECT_ID(N'[mkt].[DeliveryNoteLines]', N'U') IS NOT NULL
        THROW 50001, 'Unexpected state: both legacy and new table names exist for ZZDeliveryNoteLines/DeliveryNoteLines.', 1;
    ELSE IF OBJECT_ID(N'[mkt].[DeliveryNoteLines]', N'U') IS NULL
        THROW 50002, 'Unexpected state: neither legacy nor new table exists for ZZDeliveryNoteLines/DeliveryNoteLines.', 1;
    IF OBJECT_ID(N'[mkt].[ZZDeliveryNoteLineTotals]', N'U') IS NOT NULL
       AND OBJECT_ID(N'[mkt].[DeliveryNoteLineTotals]', N'U') IS NULL
        EXEC sys.sp_rename N'[mkt].[ZZDeliveryNoteLineTotals]', N'DeliveryNoteLineTotals', N'OBJECT';
    ELSE IF OBJECT_ID(N'[mkt].[ZZDeliveryNoteLineTotals]', N'U') IS NOT NULL
            AND OBJECT_ID(N'[mkt].[DeliveryNoteLineTotals]', N'U') IS NOT NULL
        THROW 50001, 'Unexpected state: both legacy and new table names exist for ZZDeliveryNoteLineTotals/DeliveryNoteLineTotals.', 1;
    ELSE IF OBJECT_ID(N'[mkt].[DeliveryNoteLineTotals]', N'U') IS NULL
        THROW 50002, 'Unexpected state: neither legacy nor new table exists for ZZDeliveryNoteLineTotals/DeliveryNoteLineTotals.', 1;
    IF OBJECT_ID(N'[mkt].[ZZProductStockItem]', N'U') IS NOT NULL
       AND OBJECT_ID(N'[mkt].[ProductStockItem]', N'U') IS NULL
        EXEC sys.sp_rename N'[mkt].[ZZProductStockItem]', N'ProductStockItem', N'OBJECT';
    ELSE IF OBJECT_ID(N'[mkt].[ZZProductStockItem]', N'U') IS NOT NULL
            AND OBJECT_ID(N'[mkt].[ProductStockItem]', N'U') IS NOT NULL
        THROW 50001, 'Unexpected state: both legacy and new table names exist for ZZProductStockItem/ProductStockItem.', 1;
    ELSE IF OBJECT_ID(N'[mkt].[ProductStockItem]', N'U') IS NULL
        THROW 50002, 'Unexpected state: neither legacy nor new table exists for ZZProductStockItem/ProductStockItem.', 1;
    IF OBJECT_ID(N'[mkt].[ZZProductBrand]', N'U') IS NOT NULL
       AND OBJECT_ID(N'[mkt].[ProductBrand]', N'U') IS NULL
        EXEC sys.sp_rename N'[mkt].[ZZProductBrand]', N'ProductBrand', N'OBJECT';
    ELSE IF OBJECT_ID(N'[mkt].[ZZProductBrand]', N'U') IS NOT NULL
            AND OBJECT_ID(N'[mkt].[ProductBrand]', N'U') IS NOT NULL
        THROW 50001, 'Unexpected state: both legacy and new table names exist for ZZProductBrand/ProductBrand.', 1;
    ELSE IF OBJECT_ID(N'[mkt].[ProductBrand]', N'U') IS NULL
        THROW 50002, 'Unexpected state: neither legacy nor new table exists for ZZProductBrand/ProductBrand.', 1;
    IF OBJECT_ID(N'[mkt].[ZZProductSize]', N'U') IS NOT NULL
       AND OBJECT_ID(N'[mkt].[ProductSize]', N'U') IS NULL
        EXEC sys.sp_rename N'[mkt].[ZZProductSize]', N'ProductSize', N'OBJECT';
    ELSE IF OBJECT_ID(N'[mkt].[ZZProductSize]', N'U') IS NOT NULL
            AND OBJECT_ID(N'[mkt].[ProductSize]', N'U') IS NOT NULL
        THROW 50001, 'Unexpected state: both legacy and new table names exist for ZZProductSize/ProductSize.', 1;
    ELSE IF OBJECT_ID(N'[mkt].[ProductSize]', N'U') IS NULL
        THROW 50002, 'Unexpected state: neither legacy nor new table exists for ZZProductSize/ProductSize.', 1;
    IF OBJECT_ID(N'[mkt].[ZZProductClass]', N'U') IS NOT NULL
       AND OBJECT_ID(N'[mkt].[ProductClass]', N'U') IS NULL
        EXEC sys.sp_rename N'[mkt].[ZZProductClass]', N'ProductClass', N'OBJECT';
    ELSE IF OBJECT_ID(N'[mkt].[ZZProductClass]', N'U') IS NOT NULL
            AND OBJECT_ID(N'[mkt].[ProductClass]', N'U') IS NOT NULL
        THROW 50001, 'Unexpected state: both legacy and new table names exist for ZZProductClass/ProductClass.', 1;
    ELSE IF OBJECT_ID(N'[mkt].[ProductClass]', N'U') IS NULL
        THROW 50002, 'Unexpected state: neither legacy nor new table exists for ZZProductClass/ProductClass.', 1;
    IF OBJECT_ID(N'[mkt].[ZZProductWeight]', N'U') IS NOT NULL
       AND OBJECT_ID(N'[mkt].[ProductWeight]', N'U') IS NULL
        EXEC sys.sp_rename N'[mkt].[ZZProductWeight]', N'ProductWeight', N'OBJECT';
    ELSE IF OBJECT_ID(N'[mkt].[ZZProductWeight]', N'U') IS NOT NULL
            AND OBJECT_ID(N'[mkt].[ProductWeight]', N'U') IS NOT NULL
        THROW 50001, 'Unexpected state: both legacy and new table names exist for ZZProductWeight/ProductWeight.', 1;
    ELSE IF OBJECT_ID(N'[mkt].[ProductWeight]', N'U') IS NULL
        THROW 50002, 'Unexpected state: neither legacy nor new table exists for ZZProductWeight/ProductWeight.', 1;
    IF OBJECT_ID(N'[mkt].[ZZSalesLines]', N'U') IS NOT NULL
       AND OBJECT_ID(N'[mkt].[SalesLines]', N'U') IS NULL
        EXEC sys.sp_rename N'[mkt].[ZZSalesLines]', N'SalesLines', N'OBJECT';
    ELSE IF OBJECT_ID(N'[mkt].[ZZSalesLines]', N'U') IS NOT NULL
            AND OBJECT_ID(N'[mkt].[SalesLines]', N'U') IS NOT NULL
        THROW 50001, 'Unexpected state: both legacy and new table names exist for ZZSalesLines/SalesLines.', 1;
    ELSE IF OBJECT_ID(N'[mkt].[SalesLines]', N'U') IS NULL
        THROW 50002, 'Unexpected state: neither legacy nor new table exists for ZZSalesLines/SalesLines.', 1;
    IF OBJECT_ID(N'[mkt].[ZZInvoiceHeader]', N'U') IS NOT NULL
       AND OBJECT_ID(N'[mkt].[InvoiceHeader]', N'U') IS NULL
        EXEC sys.sp_rename N'[mkt].[ZZInvoiceHeader]', N'InvoiceHeader', N'OBJECT';
    ELSE IF OBJECT_ID(N'[mkt].[ZZInvoiceHeader]', N'U') IS NOT NULL
            AND OBJECT_ID(N'[mkt].[InvoiceHeader]', N'U') IS NOT NULL
        THROW 50001, 'Unexpected state: both legacy and new table names exist for ZZInvoiceHeader/InvoiceHeader.', 1;
    ELSE IF OBJECT_ID(N'[mkt].[InvoiceHeader]', N'U') IS NULL
        THROW 50002, 'Unexpected state: neither legacy nor new table exists for ZZInvoiceHeader/InvoiceHeader.', 1;
    IF OBJECT_ID(N'[mkt].[ZZInvoiceLines]', N'U') IS NOT NULL
       AND OBJECT_ID(N'[mkt].[InvoiceLines]', N'U') IS NULL
        EXEC sys.sp_rename N'[mkt].[ZZInvoiceLines]', N'InvoiceLines', N'OBJECT';
    ELSE IF OBJECT_ID(N'[mkt].[ZZInvoiceLines]', N'U') IS NOT NULL
            AND OBJECT_ID(N'[mkt].[InvoiceLines]', N'U') IS NOT NULL
        THROW 50001, 'Unexpected state: both legacy and new table names exist for ZZInvoiceLines/InvoiceLines.', 1;
    ELSE IF OBJECT_ID(N'[mkt].[InvoiceLines]', N'U') IS NULL
        THROW 50002, 'Unexpected state: neither legacy nor new table exists for ZZInvoiceLines/InvoiceLines.', 1;
    IF OBJECT_ID(N'[mkt].[ZZMarketDataTrn]', N'U') IS NOT NULL
       AND OBJECT_ID(N'[mkt].[MarketDataTrn]', N'U') IS NULL
        EXEC sys.sp_rename N'[mkt].[ZZMarketDataTrn]', N'MarketDataTrn', N'OBJECT';
    ELSE IF OBJECT_ID(N'[mkt].[ZZMarketDataTrn]', N'U') IS NOT NULL
            AND OBJECT_ID(N'[mkt].[MarketDataTrn]', N'U') IS NOT NULL
        THROW 50001, 'Unexpected state: both legacy and new table names exist for ZZMarketDataTrn/MarketDataTrn.', 1;
    ELSE IF OBJECT_ID(N'[mkt].[MarketDataTrn]', N'U') IS NULL
        THROW 50002, 'Unexpected state: neither legacy nor new table exists for ZZMarketDataTrn/MarketDataTrn.', 1;
    IF OBJECT_ID(N'[mkt].[ZZDelQuantities]', N'U') IS NOT NULL
       AND OBJECT_ID(N'[mkt].[DelQuantities]', N'U') IS NULL
        EXEC sys.sp_rename N'[mkt].[ZZDelQuantities]', N'DelQuantities', N'OBJECT';
    ELSE IF OBJECT_ID(N'[mkt].[ZZDelQuantities]', N'U') IS NOT NULL
            AND OBJECT_ID(N'[mkt].[DelQuantities]', N'U') IS NOT NULL
        THROW 50001, 'Unexpected state: both legacy and new table names exist for ZZDelQuantities/DelQuantities.', 1;
    ELSE IF OBJECT_ID(N'[mkt].[DelQuantities]', N'U') IS NULL
        THROW 50002, 'Unexpected state: neither legacy nor new table exists for ZZDelQuantities/DelQuantities.', 1;
    IF OBJECT_ID(N'[mkt].[ZZFreshLinqImport]', N'U') IS NOT NULL
       AND OBJECT_ID(N'[mkt].[FreshLinqImport]', N'U') IS NULL
        EXEC sys.sp_rename N'[mkt].[ZZFreshLinqImport]', N'FreshLinqImport', N'OBJECT';
    ELSE IF OBJECT_ID(N'[mkt].[ZZFreshLinqImport]', N'U') IS NOT NULL
            AND OBJECT_ID(N'[mkt].[FreshLinqImport]', N'U') IS NOT NULL
        THROW 50001, 'Unexpected state: both legacy and new table names exist for ZZFreshLinqImport/FreshLinqImport.', 1;
    ELSE IF OBJECT_ID(N'[mkt].[FreshLinqImport]', N'U') IS NULL
        THROW 50002, 'Unexpected state: neither legacy nor new table exists for ZZFreshLinqImport/FreshLinqImport.', 1;
    IF OBJECT_ID(N'[mkt].[ZZTaxRates]', N'U') IS NOT NULL
       AND OBJECT_ID(N'[mkt].[TaxRates]', N'U') IS NULL
        EXEC sys.sp_rename N'[mkt].[ZZTaxRates]', N'TaxRates', N'OBJECT';
    ELSE IF OBJECT_ID(N'[mkt].[ZZTaxRates]', N'U') IS NOT NULL
            AND OBJECT_ID(N'[mkt].[TaxRates]', N'U') IS NOT NULL
        THROW 50001, 'Unexpected state: both legacy and new table names exist for ZZTaxRates/TaxRates.', 1;
    ELSE IF OBJECT_ID(N'[mkt].[TaxRates]', N'U') IS NULL
        THROW 50002, 'Unexpected state: neither legacy nor new table exists for ZZTaxRates/TaxRates.', 1;
    IF OBJECT_ID(N'[mkt].[_uvMarketProductWhseBase]', N'V') IS NOT NULL
       AND OBJECT_ID(N'[mkt].[_uvMarketStockItemWhseBase]', N'V') IS NULL
        EXEC sys.sp_rename N'[mkt].[_uvMarketProductWhseBase]', N'_uvMarketStockItemWhseBase', N'OBJECT';
    ELSE IF OBJECT_ID(N'[mkt].[_uvMarketProductWhseBase]', N'V') IS NOT NULL
            AND OBJECT_ID(N'[mkt].[_uvMarketStockItemWhseBase]', N'V') IS NOT NULL
        THROW 50003, 'Unexpected state: both legacy and new view names exist for _uvMarketProductWhseBase/_uvMarketStockItemWhseBase.', 1;
    ELSE IF OBJECT_ID(N'[mkt].[_uvMarketStockItemWhseBase]', N'V') IS NULL
        THROW 50004, 'Unexpected state: neither legacy nor new view exists for _uvMarketProductWhseBase/_uvMarketStockItemWhseBase.', 1;
    IF OBJECT_ID(N'[mkt].[_uvMarketProductWhse]', N'V') IS NOT NULL
       AND OBJECT_ID(N'[mkt].[_uvMarketStockItemWhse]', N'V') IS NULL
        EXEC sys.sp_rename N'[mkt].[_uvMarketProductWhse]', N'_uvMarketStockItemWhse', N'OBJECT';
    ELSE IF OBJECT_ID(N'[mkt].[_uvMarketProductWhse]', N'V') IS NOT NULL
            AND OBJECT_ID(N'[mkt].[_uvMarketStockItemWhse]', N'V') IS NOT NULL
        THROW 50003, 'Unexpected state: both legacy and new view names exist for _uvMarketProductWhse/_uvMarketStockItemWhse.', 1;
    ELSE IF OBJECT_ID(N'[mkt].[_uvMarketStockItemWhse]', N'V') IS NULL
        THROW 50004, 'Unexpected state: neither legacy nor new view exists for _uvMarketProductWhse/_uvMarketStockItemWhse.', 1;
    IF OBJECT_ID(N'[mkt].[_uvMarketProductComm]', N'V') IS NOT NULL
       AND OBJECT_ID(N'[mkt].[_uvMarketStockItemComm]', N'V') IS NULL
        EXEC sys.sp_rename N'[mkt].[_uvMarketProductComm]', N'_uvMarketStockItemComm', N'OBJECT';
    ELSE IF OBJECT_ID(N'[mkt].[_uvMarketProductComm]', N'V') IS NOT NULL
            AND OBJECT_ID(N'[mkt].[_uvMarketStockItemComm]', N'V') IS NOT NULL
        THROW 50003, 'Unexpected state: both legacy and new view names exist for _uvMarketProductComm/_uvMarketStockItemComm.', 1;
    ELSE IF OBJECT_ID(N'[mkt].[_uvMarketStockItemComm]', N'V') IS NULL
        THROW 50004, 'Unexpected state: neither legacy nor new view exists for _uvMarketProductComm/_uvMarketStockItemComm.', 1;
    IF OBJECT_ID(N'[mkt].[_uvMarketProduct]', N'V') IS NOT NULL
       AND OBJECT_ID(N'[mkt].[_uvMarketStockItem]', N'V') IS NULL
        EXEC sys.sp_rename N'[mkt].[_uvMarketProduct]', N'_uvMarketStockItem', N'OBJECT';
    ELSE IF OBJECT_ID(N'[mkt].[_uvMarketProduct]', N'V') IS NOT NULL
            AND OBJECT_ID(N'[mkt].[_uvMarketStockItem]', N'V') IS NOT NULL
        THROW 50003, 'Unexpected state: both legacy and new view names exist for _uvMarketProduct/_uvMarketStockItem.', 1;
    ELSE IF OBJECT_ID(N'[mkt].[_uvMarketStockItem]', N'V') IS NULL
        THROW 50004, 'Unexpected state: neither legacy nor new view exists for _uvMarketProduct/_uvMarketStockItem.', 1;
    IF COL_LENGTH(N'[mkt].[ProductStockItem]', N'ProductIndex') IS NOT NULL
       AND COL_LENGTH(N'[mkt].[ProductStockItem]', N'CropId') IS NULL
        EXEC sys.sp_rename N'[mkt].[ProductStockItem].[ProductIndex]', N'CropId', N'COLUMN';
    ELSE IF COL_LENGTH(N'[mkt].[ProductStockItem]', N'ProductIndex') IS NOT NULL
            AND COL_LENGTH(N'[mkt].[ProductStockItem]', N'CropId') IS NOT NULL
        THROW 50005, 'Unexpected state: both legacy and new columns exist for ProductStockItem.ProductIndex/CropId.', 1;
    ELSE IF COL_LENGTH(N'[mkt].[ProductStockItem]', N'CropId') IS NULL
        THROW 50006, 'Unexpected state: neither legacy nor new column exists for ProductStockItem.ProductIndex/CropId.', 1;
    IF COL_LENGTH(N'[mkt].[ProductStockItem]', N'ProductTypeIndex') IS NOT NULL
       AND COL_LENGTH(N'[mkt].[ProductStockItem]', N'VarietyId') IS NULL
        EXEC sys.sp_rename N'[mkt].[ProductStockItem].[ProductTypeIndex]', N'VarietyId', N'COLUMN';
    ELSE IF COL_LENGTH(N'[mkt].[ProductStockItem]', N'ProductTypeIndex') IS NOT NULL
            AND COL_LENGTH(N'[mkt].[ProductStockItem]', N'VarietyId') IS NOT NULL
        THROW 50005, 'Unexpected state: both legacy and new columns exist for ProductStockItem.ProductTypeIndex/VarietyId.', 1;
    ELSE IF COL_LENGTH(N'[mkt].[ProductStockItem]', N'VarietyId') IS NULL
        THROW 50006, 'Unexpected state: neither legacy nor new column exists for ProductStockItem.ProductTypeIndex/VarietyId.', 1;
    IF COL_LENGTH(N'[mkt].[ProductStockItem]', N'Product') IS NOT NULL
       AND COL_LENGTH(N'[mkt].[ProductStockItem]', N'Crop') IS NULL
        EXEC sys.sp_rename N'[mkt].[ProductStockItem].[Product]', N'Crop', N'COLUMN';
    ELSE IF COL_LENGTH(N'[mkt].[ProductStockItem]', N'Product') IS NOT NULL
            AND COL_LENGTH(N'[mkt].[ProductStockItem]', N'Crop') IS NOT NULL
        THROW 50005, 'Unexpected state: both legacy and new columns exist for ProductStockItem.Product/Crop.', 1;
    ELSE IF COL_LENGTH(N'[mkt].[ProductStockItem]', N'Crop') IS NULL
        THROW 50006, 'Unexpected state: neither legacy nor new column exists for ProductStockItem.Product/Crop.', 1;

    -- Integrity prechecks; no records are changed.
    IF EXISTS (SELECT 1 FROM mkt.ProductStockItem p WHERE p.CropId IS NOT NULL
               AND NOT EXISTS (SELECT 1 FROM agr.Crop c WHERE c.IdCrop = p.CropId))
        THROW 50007, 'Orphaned CropId values exist in mkt.ProductStockItem.', 1;
    IF EXISTS (SELECT 1 FROM mkt.ProductStockItem p WHERE p.VarietyId IS NOT NULL
               AND NOT EXISTS (SELECT 1 FROM agr.Variety v WHERE v.IdVariety = p.VarietyId))
        THROW 50008, 'Orphaned VarietyId values exist in mkt.ProductStockItem.', 1;

    -- Recreate affected modules after table, column and view renames.

    -- Create this base view before dependent Market views.
    EXEC(N'
CREATE OR ALTER VIEW [mkt].[_uvMarketStockItem] as
Select DISTINCT
	STK.StockLink,STK.Code ProductCode,STK.Description_1 ProductDescription,TAX.TaxRate,DET.TTInvID,ItemActive--,WH.Code
	,MSTK.Crop AS Crop	,MSTK.Variety AS Variety	,Class	,Mass	,Size	,Brand,WEI.ProductWeightKg WeightKgPerUnit
	,STK.ufIIPalletTotal UnitsPerPallet
	,Case WHEN BomMasterKey is NULL THEN ''Not Created'' ELSE ''Created'' END as BOMCreated
	,BomID
	,CASE WHEN BomMasterKey iS NULL THEN 0 ELSE 1 END as BOMLinesExist
	,AverageCost
from [UB_UITDRAAI_BDY].dbo.StkItem STK
LEFT JOIN (
			Select BomStockLink,BomID
			from [UB_UITDRAAI_BDY].dbo.BomMast
			)MAS on MAS.BomStockLink = STK.StockLink
LEFT JOIN (Select Distinct BomMasterKey from [UB_UITDRAAI_BDY].dbo.BomComp)COMP on COMP.BomMasterKey = MAS.BomID
JOIN (
	Select * from [UB_UITDRAAI_BDY].dbo._etblStockDetails
	) DET on DET.StockID = STK.StockLink
LEFT JOIN (
			Select idGrpTbl,StGroup from [UB_UITDRAAI_BDY].dbo.GrpTbl
			) GRP on GRP.idGrpTbl = DET.GroupID
JOIN (
	Select * from [UB_UITDRAAI_BDY].dbo.WhseMst where KnownAs = ''Market''
	)WH on WH.WhseLink = DET.WhseID
JOIN [UB_UITDRAAI_BDY].dbo.TaxRate TAX on TAX.idTaxRate = DET.TTInvID
JOIN (Select * from mkt.[ProductStockItem]) MSTK on MSTK.ProductEvoStockLink = STK.StockLink
JOIN mkt.[ProductWeight] WEI on WEI.ProductWeightIndex = MSTK.ProductWeightIndex
LEFT JOIN (Select * from [UB_UITDRAAI_BDY].dbo._etblStockCosts where WhseID = 0)COST on COST.StockID = STK.StockLink
where ItemActive = 1
and StGroup <> ''2500-Packing Materia''
');

    -- mkt._uvBOMTemplates
    EXEC(N'CREATE OR ALTER VIEW [mkt].[_uvBOMTemplates] as
Select 
	PRD1.StockLink
	,PRD1.ProductCode,PRD1.ProductDescription,PRD1.Crop AS Crop,PRD1.Mass,PRD1.Brand
	,TemplateStockLink,TemplateProductCode,TemplateProductDescription
	,TEMPL.BomID TemplateBomID
	----Select *
from mkt.[_uvMarketStockItem]  PRD1
OUTER APPLY	(
			Select TOP 1
				StockLink TemplateStockLink,ProductCode TemplateProductCode,ProductDescription TemplateProductDescription
				,PRD2.Crop TemplateCrop
				,Mass TemplateMass
				,Brand TemplateBrand
				,BomStockLink
				,PRD2.BomID
				--Select *
			from mkt.[_uvMarketStockItem] PRD2
			JOIN  (Select BomID,BomStockLink from [UB_UITDRAAI_BDY].dbo.BomMast)MAS on MAS.BomStockLink = PRD2.StockLink
			where BOMCreated = ''Created''
			and PRD1.Crop = PRD2.Crop
			and PRD1.Mass = PRD2.Mass
			and PRD1.Brand = PRD2.Brand
			and PRD1.StockLink <> PRD2.StockLink
			)TEMPL --on Product = TemplateCrop and Mass =  TemplateMass and Brand = TemplateBrand

where PRD1.BOMCreated = ''Not Created''
and TEMPL.BomID is not NULL
');

    -- mkt._uvCreditNoteList
    EXEC(N'CREATE OR ALTER VIEW [mkt].[_uvCreditNoteList] as
Select 
	ORDIndex,CRIndex
	,ORDOrderNum,CROrderNum,INVH.InvoiceEvoSONumber
	,ORDExtOrderNum,CRExtOrderNum,INVh.InvoiceEvoExtOrder
	--,ORDDeliveryNote
	,ORDInvNumber,CRDeliveryNote,INVH.InvoiceEvoInvNumber
	,InvoiceIndex INVInvoiceIndex
from 
(
Select 
	AutoIndex ORDIndex
	,DocType
	,ExtOrderNum ORDExtOrderNum
	,OrderNum ORDOrderNum
	,DeliveryNote ORDDeliveryNote
	,InvNumber ORDInvNumber
from [UB_UITDRAAI_BDY].dbo.InvNum NUM
where DocType = 4
)ORD
JOIN 
(
Select 
	AutoIndex CRIndex
	,DocType CrDocType
	,InvNumber CRInvNumber
	,ExtOrderNum CRExtOrderNum
	,OrderNum CROrderNum
	,DeliveryNote CRDeliveryNote
	--,* 
from [UB_UITDRAAI_BDY].dbo.InvNum NUM
where DocType = 1
)CR on ORDExtOrderNum = CRExtOrderNum and ORDOrderNum = CROrderNum and ORDInvNumber = CRDeliveryNote 
JOIN (
Select InvoiceIndex,InvoiceEvoSONumber	,InvoiceEvoInvNumber	,InvoiceEvoExtOrder
from [mkt].[InvoiceHeader]
)INVH on InvoiceEvoInvNumber = ORDInvNumber and InvoiceEvoSONumber = ORDOrderNum and InvoiceEvoExtOrder = ORDExtOrderNum

--Select * 
--from [dbo].[InvoiceLines]
');

    -- mkt._uvDailySalesTotals
    EXEC(N'CREATE OR ALTER VIEW [mkt].[_uvDailySalesTotals] as
Select --TOP 1
	DelMarketId,SalesStockId
	,SalesDate LastSalesDate
	,SUM(GrossSalesAmnt) GrossSalesAmnt
	,SUM(SalesQty) SalesQty
	
	--Select *
from [mkt].[SalesLines] LIN
JOIN [mkt].[DeliveryNoteLines] DELLIN on LIN.SalesDelLineId = DELLIN.DelLineIndex
JOIN [mkt].[DeliveryNoteHeader] DELHEA on DELHEA.DelIndex = DELLIN.DelHeaderId
GROUP BY DelMarketId,SalesStockId,SalesDate
HAVING SUM(SalesQty) <> 0
');

    -- mkt._uvDelLinCommission
    EXEC(N'
CREATE OR ALTER VIEW [mkt].[_uvDelLinCommission] as
Select DelLineIndex,DelHeaderId  ,AgentComm,MarketComm
from mkt.DeliveryNoteLines LN
JOIN
	(
	SELECT 
	DelIndex,ISNULL(AGENT.AgentComm, 0) AgentComm
	,ISNULL( AGENT.MarketComm, 0) MarketComm
	--Select *
	FROM mkt.DeliveryNoteHeader HEA
	OUTER APPLY (
			Select TOP 1 DelLineStockId ,CropId--, DelLineIndex
			from mkt.DeliveryNoteLines LN
			JOIN (Select * from mkt.[ProductStockItem])STK on STK.ProductEvoStockLink = LN.DelLineStockId
			where DelHeaderId = HEA.DelIndex
	--	and  DelLineIndex = 349
			)LIN
	Join mkt._uvMarketAgent AGENT on AGENT.DCLink = HEA.DeliClientId

	)ZZ on ZZ.DelIndex = LN.DelHeaderId
--WHERE LN.DelLineIndex = ''349''
');

    -- mkt._uvDelNoteVSMktTrn
    EXEC(N'


CREATE OR ALTER VIEW [mkt].[_uvDelNoteVSMktTrn] as
SELECT 
	DelHeaderId,
	HEA.DelNoteNo, 
	LIN.DelLineIndex,
	DelLineStockId,
	LIN.DelLineQuantityBags AS DelQtySent,
	ProductCode AS DelProductCode,
	ProductDescription AS DelProductDescription,
	TRN.ConsignmentID AS TrnConsignmentID,
	TRN.DelNoteNo AS TrnDelNoteNo,
	TRN.Product AS TrnProduct,
	TRN.Variety AS TrnVariety,
	TRN.Size AS TrnSize,
	TRN.Class AS TrnClass,
	TRN.Mass_kg AS TrnMass,
	TRN.Brand AS TrnBrand,
	TRN.QtySent AS TrnQtySent,
	SAL.SoldPerLine TotalSalesQty,
	INV.InvoicedPerLine TotalInvoicedQty
FROM 
	mkt.[DeliveryNoteLines] LIN
FULL OUTER JOIN (
	SELECT DISTINCT 
		ConsignmentID, DelNoteNo, Product, Variety, Size, Class, Container, Mass_kg, Brand, QtySent, Deleted
	FROM 
		mkt.[MarketDataTrn]
	WHERE Deleted <> 1
) TRN ON TRN.ConsignmentID = LIN.ConsignmentID
LEFT JOIN mkt.[_uvMarketStockItem] PRD ON PRD.StockLink = LIN.DelLineStockId
--Fetches DelNoteNo and DelDate
LEFT JOIN (
	SELECT 
		DelIndex, DelNoteNo, DelDate 
	FROM 
		mkt.[DeliveryNoteHeader]
) HEA ON HEA.DelIndex = LIN.DelHeaderId
--Fetches Total sales and invoiced quantities for each line
LEFT JOIN (
	Select 
		SalesDelLineId,SUM(SalesQty) SoldPerLine,SUM(GrossSalesAmnt) SalesGrossAmnt,SUM(NettSalesAmnt) SalesNettAmnt
		--Select * 
	from mkt.[SalesLines] SAL
	GROUP BY SalesDelLineId

) SAL ON SAL.SalesDelLineId = LIN.DelLineIndex
LEFT JOIN 
		(
		Select 
			SalesDelLineId,SUM(SalesQty) InvoicedPerLine
			--Select * 
		from mkt.[SalesLines] SAL
		JOIN (Select InvoiceSaleLineIndex from mkt.[InvoiceLines])INVLIN on InvoiceSaleLineIndex = SalesLineIndex
		GROUP BY SalesDelLineId
)INV on INV.SalesDelLineId = LIN.DelLineIndex

');

    -- mkt._uvDelQuantities
    EXEC(N'


CREATE OR ALTER VIEW [mkt].[_uvDelQuantities] as
Select 
	DelLineIndex ,DelHeaderId , HEA.DelNoteNo, HEA.DeliClientId Agent,HEA.DelMarketId DelPackhouse, HEA.DelDate
	,BS.BSProjectId,DelLineStockId
	,DelLineQuantityBags TotalQtyDelivered
	,DelLinePriceEstimate EstimatedPrice
	,DelLinePriceEstimate*DelLineQuantityBags EstimatedAmnt
	,WeightKgPerUnit * DelLineQuantityBags TotalWeightDelivered

	,ISNULL(SoldPerLine,0) TotalQtySold
	,ISNULL(SalesGrossAmnt,0) SalesGrossAmnt
	,ISNULL(SalesNettAmnt,0) SalesNettAmnt
	,WeightKgPerUnit * ISNULL(SoldPerLine,0) TotalWeightSold

	,DelLineQuantityBags-ISNULL(SoldPerLine,0) AvailableQtyForSale
	,ISNULL(InvoicedPerLine,0) TotalQtyInvoiced
	,ISNULL(InvoicedGrossAmnt,0) InvoicedGrossAmnt
	,ISNULL(InvoicedNettAmnt,0) InvoicedNettAmnt
	,WeightKgPerUnit * ISNULL(InvoicedPerLine,0) TotalWeightInvoiced

	

	,DelLineQuantityBags-ISNULL(InvoicedPerLine,0) TotalNotInvoiced
	,CASE WHEN DelLineQuantityBags-ISNULL(InvoicedPerLine,0) = 0 THEN 1 ELSE 0 END as LineFullyInvoiced 
	,ISNULL(DestroyedQty,0) DestroyedQty	
	,ISNULL(DestroyedGrossSalesAmnt,0) DestroyedGrossSalesAmnt	
	,ISNULL(DestroyedNettSalesAmnt,0) DestroyedNettSalesAmnt

	,UnitsPerPallet
	,DelLineQuantityBags /(CASE WHEN ISNULL(UnitsPerPallet,0)=0 THEN 110 ELSE UnitsPerPallet END) PalletsDelivered
--Select *
from mkt.[DeliveryNoteLines] DELLIN
JOIN mkt.[_uvMarketStockItem] PRD on PRD.StockLink = DELLIN.DelLineStockId
LEFT JOIN 
		(
		Select 
			SalesDelLineId,SUM(SalesQty) InvoicedPerLine,SUM(GrossSalesAmnt) InvoicedGrossAmnt,SUM(NettSalesAmnt) InvoicedNettAmnt
			--Select * 
		from mkt.[SalesLines] SAL
		GROUP BY SalesDelLineId
		)INV on INV.SalesDelLineId = DELLIN.DelLineIndex
LEFT JOIN 
		(
		Select 
			SalesDelLineId,SUM(SalesQty) SoldPerLine,SUM(GrossSalesAmnt) SalesGrossAmnt,SUM(NettSalesAmnt) SalesNettAmnt
			,SUM(CASE WHEN SAL.Destroyed = 1 THEN SalesQty ELSE 0 END) DestroyedQty
			,SUM(CASE WHEN SAL.Destroyed = 1 THEN GrossSalesAmnt ELSE 0 END) DestroyedGrossSalesAmnt
			,SUM(CASE WHEN SAL.Destroyed = 1 THEN NettSalesAmnt ELSE 0 END) DestroyedNettSalesAmnt
			--Select * 
		from mkt.[SalesLines] SAL
		GROUP BY SalesDelLineId
		)SAL on SAL.SalesDelLineId = DELLIN.DelLineIndex
JOIN mkt.DeliveryNoteHeader HEA on HEA.DelIndex = DELLIN.DelHeaderId
JOIN agr.BlockSeasons BS on BS.IdBlockSeason = DELLIN.DelLineBlockSeasonId
');

    -- mkt._uvInvoiceSOStatus
    EXEC(N'


CREATE OR ALTER VIEW [mkt].[_uvInvoiceSOStatus] as
Select 
	InvoiceIndex, InvoiceDate, InvoiceDelNoteNo, InvoiceNo
	,AgentName ,InvoiceTaxRate, InvoiceGross, InvoiceTotalDeducted, InvoiceAgentCommIncl, InvoiceMarketCommIncl, InvoiceOtherCostsIncl, InvoiceNett
	,InvoiceQty
	,InvoiceEvoSONumber,InvNumber EvoInvNumber
	,CASE WHEN DocState = 1 THEN ''Unprocessed''
	WHEN DocState = 3 THEN ''Partially Processed''
	WHEN DocState = 4 THEN ''Processed''
	WHEN DocState = 7 THEN ''Cancelled'' ELSE ''Other'' END as Status
	--Select *
from mkt.[InvoiceHeader] INHEA
 JOIN (
		Select 
			DCLink	,Account, Name AgentName
		--Select *
		from mkt.[_uvMarketAgent] 
			)AGENT ON AGENT.DCLink = INHEA.InvoiceiClientId
JOIN (
		Select OrderNum,ExtOrderNum,InvNumber,DocState,AccountID, InvTotIncl InvoiceNett 
		--Select *
		from [UB_UITDRAAI_BDY].dbo.InvNum 
		where DocType = 4

		) NUM on NUM.OrderNum = INHEA.InvoiceEvoSONumber
--where InvoiceNo = ''32528998''
');

    -- mkt._uvLastTransportCost
    EXEC(N'
CREATE OR ALTER VIEW [mkt].[_uvLastTransportCost] as
Select TransporterAccount,TransporterName,PackhouseLink,Packhouse,AgentDestination,DelDate LastDelDate,DelTransportCostExcl LastTransportCost
from 
	(
	Select TransporterAccount,TransporterName ,AgentDestination,WhseLink PackhouseLink,MarketName Packhouse
	from mkt._uvMarketTransporter
	CROSS JOIN (Select Distinct AgentDestination from mkt._uvMarketAgent where AgentDestination is not NULL)DEST
	CROSS JOIN (Select * from mkt._uvMarkets) PAC
	)TRANSCOM
OUTER APPLY
	(
	Select TOP 1 * from (
					Select DelDate,TransporterAccount TRTransporterAccount--	,TransporterName
					,MarketName TRPackhouse,AgentDestination TRAgentDestination,DelTransportCostExcl
					from (
								Select * from mkt.[DeliveryNoteHeader]
								) HEA
					LEFT JOIN (Select * from mkt._uvMarketAgent)AGENT on AGENT.DCLink = HEA.DeliClientId
					LEFT JOIN (Select * from mkt._uvMarkets) PAC on WhseLink = DelMarketId
					LEFT JOIN (Select * from mkt._uvMarketTransporter)TRANS on  TRANS.TransporterAccount = HEA.DelTransporter
					where HEA.DelTransportCostExcl is not NULL
					and AgentDestination is not NULL
					)TRNS
	where TRTransporterAccount = TransporterAccount
	and AgentDestination = TRAgentDestination
	and Packhouse = TRPackhouse
	ORDER BY DelDate Desc
	)TRN
WHERE DelDate is not NULL
');

    -- mkt._uvManufactureDashboard
    EXEC(N'
CREATE OR ALTER VIEW [mkt].[_uvManufactureDashboard] as
Select 
	PRD.ProductCode,PRD.ProductDescription,PRD.BOMCreated,DEL.DellineStockId
	,PCK.PackhouseCode ,PCK.PackhouseName
	
	,DEL.DeliveredNotInvoiced
	,ISNULL(QtyOnSO,0) QtyOnSO	
	,DEL.DeliveredNotInvoiced+ISNULL(QtyOnSO,0) TotalNeeded
	,ISNULL(BOM.QtyOnBOM,0) QtyOnBOM
	,ISNULL(QtyOnHand,0) QtyOnHand
	,ISNULL(BOM.QtyOnBOM,0)+ISNULL(QtyOnHand,0) TotalAvailable
	,DEL.DeliveredNotInvoiced+ISNULL(QtyOnSO,0)-(ISNULL(BOM.QtyOnBOM,0)+ISNULL(QtyOnHand,0)) QtyToManufacture
--Select *
from mkt.DelQuantities DEL
JOIN mkt.[_uvMarketStockItem]PRD on PRD.StockLink = DEL.DellineStockId
JOIN mkt.[_uvPackhouses] PCK on PCK.WhseLink = DEL.DelPackhouse
LEFT JOIN mkt.[_uvQtyOnBOM] BOM on BOM.BomStockLink = DEL.DellineStockId and BOM.iManufWarehouseID = DEL.DelPackhouse
LEFT JOIN [UB_UITDRAAI_BDY].dbo._etblStockQtys QTY on QTY.StockID = DEL.DellineStockId and QTY.WhseID = DEL.DelPackhouse
--LEFT JOIN [dbo].[_uvQtyOnHand] ONH on ONH.ONHStockLink = DellineStockId and ONH.ONHWarehouseID = DelPackhouse
--LEFT JOIN _uvOrderQtyOutStanding ONSO on ONSO.UNPStockLink = DEL.DellineStockId and ONSO.UNPWarehouseID = DEL.DelPackhouse
where DEL.DeliveredNotInvoiced>0 
		OR ISNULL(QtyOnSO,0)>0 
		OR ISNULL(BOM.QtyOnBOM,0) > 0 
		OR ISNULL(QtyOnHand,0) > 0
--Select * from [dbo].[_uvMarketStockItem]
--Select * from [_uvQtyOnHand]
--Select * from [_uvQtyOnBOM]
');

    -- mkt._uvMarketDeliveryNote
    EXEC(N'

CREATE OR ALTER VIEW [mkt].[_uvMarketDeliveryNote] as
Select 
	HEA.DelIndex,HEA.DelDate,HEA.DelNoteNo,  DelQuantityBags DelTotalQuantity, HEA.DelTransportCostExcl
	,Account AgentAccount	,Name AgentName
	,MarketCode	,MarketName
	
	,P.ProjectCode	,P.ProjectName
	,P.MainProjectCode	,P.MainProjectName

	,TransporterAccount	,TransporterName	,TransporterType
	,LIN.DelLineIndex,LIN.DelLineBlockSeasonId,BS.BSSeasonYear,
             BS.BSBlockNo,BS.BSHa,DelLineStockId
	
	,ProductCode	,ProductDescription
	,STK.Crop AS Crop	,STK.Variety	,STK.Class	,STK.Mass	,STK.Size	,STK.Brand
	,WeightKgPerUnit
	
	,DelLineQuantityBags	,DelLinePriceEstimate	
	,DelLineQuantityBags*DelLinePriceEstimate EstimatedGross
	,(DelLineQuantityBags*DelLinePriceEstimate)*(100-DiscountPercent)/100*(100-CommPercent)/100 EstimatedNett
	
	,TotalQtySold	,SalesGrossAmnt,	SalesNettAmnt,AvailableQtyForSale
	
	,TotalQtyInvoiced,InvoicedGrossAmnt	,InvoicedNettAmnt	,TotalNotInvoiced
	,HEA.DelIsFullyInvoiced ,LineFullyInvoiced
	,DestroyedQty,DestroyedGrossSalesAmnt,DestroyedNettSalesAmnt
	,WeightKgPerUnit*DelLineQuantityBags WeightKgDelivered
	,WeightKgPerUnit*TotalQtyInvoiced WeightKgInvoiced
	,WeightKgPerUnit*TotalQtySold WeightKgSold

	,WeightDelivered/(CASE WHEN TotalWeightDelivered = 0 THEN 1 ELSE TotalWeightDelivered END) 
		*ISNULL(HEA.DelTransportCostExcl,0) DeliveredTransportCost
	,WeightSold/(CASE WHEN TotalWeightDelivered = 0 THEN 1 ELSE TotalWeightDelivered END) 
		*ISNULL(HEA.DelTransportCostExcl,0) SoldTransportCost
	,WeightInvoiced/(CASE WHEN TotalWeightDelivered = 0 THEN 1 ELSE TotalWeightDelivered END) 
		*ISNULL(HEA.DelTransportCostExcl,0) InvoicedTransportCost
	,CASE WHEN AGENT.Name like ''%FRESHMARK%'' THEN SalesNettAmnt*0.025 ELSE 0 END as SettlementDiscount
	--,(WeightKgPerUnit*DelLineQuantityBags)
	--Select * 
from [mkt].[DeliveryNoteHeader] HEA
JOIN (Select *,MarketComm+AgentComm CommPercent from [mkt].[_uvMarketAgent])AGENT on AGENT.DCLink = HEA.DeliClientId
JOIN [mkt].[_uvMarkets] MARK on MARK.WhseLink = HEA.DelMarketId

JOIN [mkt].[_uvMarketTransporter] TRANS on TRANS.TransporterAccount = HEA.DelTransporter
JOIN [mkt].[DeliveryNoteLines] LIN on LIN.DelHeaderId = HEA.DelIndex
LEFT JOIN [agr].[BlockSeasons] BS ON BS.IdBlockSeason = LIN.DelLineBlockSeasonId
JOIN cmn._uvProject P on P.ProjectLink = BS.BSProjectId
JOIN [mkt].[_uvMarketStockItem] STK on STK.StockLink = LIN.DelLineStockId
LEFT JOIN (
			Select 
				DelLineIndex	
				,DelHeaderId	
				,DelNoteNo	
				,Agent	
				,DelDate	
				,TotalQtyDelivered	
				,EstimatedPrice	
				,EstimatedAmnt	
				,TotalWeightDelivered WeightDelivered	
				,TotalQtySold	
				,SalesGrossAmnt	
				,SalesNettAmnt	
				,TotalWeightSold WeightSold	
				,AvailableQtyForSale	
				,TotalQtyInvoiced	
				,InvoicedGrossAmnt	
				,InvoicedNettAmnt	
				,TotalWeightInvoiced WeightInvoiced	
				,TotalNotInvoiced	
				,LineFullyInvoiced	
				,DestroyedQty	
				,DestroyedGrossSalesAmnt	
				,DestroyedNettSalesAmnt
			from [mkt].[_uvDelQuantities]
			)QTY on QTY.DelLineIndex = LIN.DelLineIndex
JOIN (
		Select DelHeaderId,DelIsFullyInvoiced,TotalWeightDelivered,TotalWeightSold,TotalWeightInvoiced from [mkt].[_uvDelQuantitiesHeader]
		) HEAQTY on HEAQTY.DelHeaderId= HEA.DelIndex
');

    -- mkt._uvMarketDeliveryNoteTbl
    EXEC(N'



CREATE OR ALTER VIEW [mkt].[_uvMarketDeliveryNoteTbl] as 
    Select 
	DelIndex,DelDate,DelNoteNo
	,LIN.DelLineQuantityBags DelTotalQuantity,LIN.DelLineTransportCostExcl DelTransportCostExcl
	,AGENT.Account AgentAccount,AGENT.Name AgentName
	,PACK.PackhouseCode,PACK.PackhouseName
	,BS.BSProjectId,PJT.ProjectCode,ProjectName,MainProjectCode,MainProjectName
	,TRANSP.TransporterAccount,TRANSP.TransporterName,TransporterType
	,DelLineIndex,DelLineStockId,PROD.ProductCode,PROD.ProductDescription
	,PROD.Crop AS Crop,PROD.Variety	,PROD.Class	,PROD.Mass	,PROD.Size	,PROD.Brand,PROD.WeightKgPerUnit

	,DelLineQuantityBags	,DelLinePriceEstimate	
	,DelLineQuantityBags*DelLinePriceEstimate EstimatedGross
	,(DelLineQuantityBags*DelLinePriceEstimate)*(100-DiscountPercent)/100*(100-(MarketComm+AgentComm))/100 EstimatedNett
	
	,DelLineTotalTotalQtySold TotalQtySold
	,DelLineTotalSalesGrossAmnt  SalesGrossAmnt
	,DelLineTotalSalesAmnt  SalesNettAmnt
	,(DelLineQuantityBags - DelLineTotalTotalQtySold) AvailableQtyForSale

	,DelLineTotalTotalQtySoldInv TotalQtyInvoiced
	,DelLineTotalSalesGrossAmntInv InvoicedGrossAmnt
	,DelLineTotalSalesNettAmntInv InvoicedNettAmnt
	,DelLineQuantityBags-DelLineTotalTotalQtySoldInv TotalNotInvoiced

	, DelIsFullyInvoiced
	,CASE WHEN DelLineQuantityBags = DelLineTotalTotalQtySoldInv THEN 1 ELSE 0 END as LineFullyInvoiced
	,DelLineTotalTotalQtySoldDestr DestroyedQty,DelLineTotalSalesGrossAmntDestr DestroyedGrossSalesAmnt
	,DelLineTotalSalesNettAmntDestr DestroyedNettSalesAmnt

	,LIN.DelLineWeightKg WeightKgDelivered
	,DelLineTotalSalesLineWeightKgInv WeightKgInvoiced
	,DelLineTotalSalesLineWeightKg WeightKgSold

	,LIN.DelLineTransportCostExcl DeliveredTransportCost
	,DelLineTotalSalesLineTransportCostExcl SoldTransportCost
	,DelLineTotalSalesLineTransportCostExclInv InvoicedTransportCost

	,LIN.DelLinePackagingCost DeliveredPackagingCost
	,DelLineTotalPackagingCost SoldPackagingCost
	,DelLineTotalPackagingCostInv InvoicedPackagingCost				
--Select *								
from mkt.[DeliveryNoteLines] LIN
JOIN mkt.[DeliveryNoteHeader] HEA on HEA.DelIndex = LIN.DelHeaderId
JOIN (Select *,MarketComm+AgentComm CommPercent from mkt.[_uvMarketAgent])AGENT on AGENT.DCLink = HEA.DeliClientId
JOIN mkt.[_uvPackhouses] PACK on PACK.WhseLink = HEA.DelMarketId
JOIN mkt.[_uvMarketStockItem] PROD on PROD.StockLink = LIN.DelLineStockId
JOIN agr.BlockSeasons BS on BS.IdBlockSeason = LIN.DelLineBlockSeasonId
JOIN cmn._uvProject PJT on PJT.ProjectLink = BS.BSProjectId
LEFT JOIN mkt.[_uvMarketTransporter] TRANSP on TRANSP.TransporterAccount = HEA.DelTransporter
LEFT JOIN mkt.[DeliveryNoteLineTotals] LINTOT on LINTOT.DelLineId = LIN.DelLineIndex
');

    -- mkt._uvMarketInvoiceLines
    EXEC(N'
CREATE OR ALTER VIEW [mkt].[_uvMarketInvoiceLines] as
--------------------------------------------------------------------
--1. Line Items Sold on the market--273909
Select 
	LIN.InvoiceLineIndex,HEA.InvoiceIndex,HEA.InvoiceDate,HEA.InvoiceNo
	,HEA.InvoiceDelNoteId,HEA.InvoiceiClientId
	,DEL.DelNoteNo,DelMarketId
	,BS.BSProjectId DelFarmId,DelTransporter
	,SAL.SalesDate,DocketNumber,SalesStockId ,PRD.ProductDescription
	,SalesQty

	,GrossSalesAmnt,DiscountAmnt
	,SAL.SalesAmnt
	
	,SAL.SalesAmnt*100/(100+SAL.TaxRate) SalesAmntExcl
	,SAL.SalesAmnt-(SAL.SalesAmnt*100/(100+SAL.TaxRate)) TaxAmnt
	,SAL.Taxrate,SAL.TaxTypeId
	,InvoiceEvoExtOrder

--Select *
from mkt.[InvoiceLines] LIN

JOIN mkt.[InvoiceHeader] HEA on HEA.InvoiceIndex = LIN.InvoiceHeaderId
JOIN mkt.[DeliveryNoteHeader] DEL on DEL.DelIndex = HEA.InvoiceDelNoteId
JOIN (
	Select SAL.SalesLineIndex,SAL.SalesDate,DocketNumber,SalesStockId ,SalesQty
	,GrossSalesAmnt,GrossSalesAmnt-SalesAmnt DiscountAmnt
	,SalesAmnt,PRD.Taxrate,TTInvID TaxTypeId,SalesDelLineId
	--Select *
	from mkt.[SalesLines]SAL
	JOIN mkt._uvMarketStockItem PRD on PRD.StockLink = SAL.SalesStockId
	) SAL on SAL.SalesLineIndex = LIN.InvoiceSaleLineIndex
JOIN mkt.[DeliveryNoteLines] DELLIN on DELLIN.DelLineIndex = SAL.SalesDelLineId
LEFT JOIN [agr].[BlockSeasons] BS ON BS.IdBlockSeason = DELLIN.DelLineBlockSeasonId
LEFT JOIN mkt.[_uvMarketStockItem] PRD on PRD.StockLink = SAL.SalesStockId

--------------------------------------------------------------------
--2. Market Commission on Invoice
--Select * from [UB_UITDRAAI_BDY].dbo._btbLInvoicelines
UNION ALL
Select 
	0 InvoiceLineIndex,InvoiceIndex,InvoiceDate,HEA.InvoiceNo,InvoiceDelNoteId,InvoiceiClientId
	,DelNoteNo	,DelMarketId	
	,BSProjectId DelFarmId	,DelTransporter
	,InvoiceDate SalesDate,NULL DocketNumber,PRD.StockLink SalesStockId,PRD.ProductDescription
	,-1 SalesQty
	,-InvoiceMarketCommIncl/InvoiceGross*PRFSalesAmnt GrossSalesAmnt,0 DiscountAmnt
	,-InvoiceMarketCommIncl/InvoiceGross*PRFSalesAmnt  SalesAmnt
	
	,-(InvoiceMarketCommIncl/InvoiceGross*PRFSalesAmnt)*100/(100+PRD.TaxRate) SalesAmntExcl
	,-(InvoiceMarketCommIncl/InvoiceGross*PRFSalesAmnt) -(-(InvoiceMarketCommIncl/InvoiceGross*PRFSalesAmnt)*100/(100+PRD.TaxRate)) TaxAmntExcl
	,PRD.TaxRate,PRD.TTInvId
	,InvoiceEvoExtOrder

from mkt.[InvoiceHeader] HEA 
JOIN 
	(
	Select 
		InvoiceHeaderId PRFInvoiceHeaderId
		,BS.BSProjectId
		,SUM(SalesAmnt)  PRFSalesAmnt
		--Select *
	from mkt.[SalesLines] SALLIN
	JOIN mkt.[DeliveryNoteLines] DELLIN on DELLIN.DelLineIndex = SALLIN.SalesDelLineId
	LEFT JOIN [agr].[BlockSeasons] BS ON BS.IdBlockSeason = DELLIN.DelLineBlockSeasonId
	JOIN  mkt.[InvoiceLines] INVLIN on INVLIN.InvoiceSaleLineIndex = SALLIN.SalesLineIndex
	GROUP BY InvoiceHeaderId,BS.BSProjectId
	)PERFARM on PERFARM.PRFInvoiceHeaderId = HEA.InvoiceIndex
JOIN (
	Select * from mkt.[DeliveryNoteHeader]
	)DEL on DEL.DelIndex = InvoiceDelNoteId
CROSS JOIN(Select * from mkt.[_uvMarketStockItemComm] where ProductCode = ''COM-MARKET'')PRD
Where HEA.InvoiceMarketCommIncl <> 0 or InvoiceGross <> 0
--------------------------------------------------------------------
--3. Agent Commission on Invoice
--Select * from [UB_UITDRAAI_BDY].dbo._btbLInvoicelines
UNION ALL
Select 
	0 InvoiceLineIndex,InvoiceIndex,InvoiceDate,HEA.InvoiceNo,InvoiceDelNoteId,InvoiceiClientId
	,DelNoteNo	,DelMarketId	
	,BSProjectId DelFarmId	,DelTransporter
	,InvoiceDate SalesDate,NULL DocketNumber,PRD.StockLink SalesStockId,PRD.ProductDescription
	,-1 SalesQty
	
	,-(InvoiceAgentCommIncl/InvoiceGross*PRFSalesAmnt) GrossSalesAmnt,0 DiscountAmnt
	,-(InvoiceAgentCommIncl/InvoiceGross*PRFSalesAmnt) SalesAmnt
	
	,-(InvoiceAgentCommIncl/InvoiceGross*PRFSalesAmnt)*100/(100+PRD.TaxRate) SalesAmntExcl
	,-(InvoiceAgentCommIncl/InvoiceGross*PRFSalesAmnt) -(-(InvoiceAgentCommIncl/InvoiceGross*PRFSalesAmnt)*100/(100+PRD.TaxRate)) TaxAmnt

	,PRD.TaxRate,PRD.TTInvId
	,InvoiceEvoExtOrder
from mkt.[InvoiceHeader] HEA 
JOIN 
	(
	Select 
		InvoiceHeaderId PRFInvoiceHeaderId
		,BS.BSProjectId
		,SUM(SalesAmnt)  PRFSalesAmnt
		--Select *
	from mkt.[SalesLines] SALLIN
	JOIN mkt.[DeliveryNoteLines] DELLIN on DELLIN.DelLineIndex = SALLIN.SalesDelLineId
LEFT JOIN [agr].[BlockSeasons] BS ON BS.IdBlockSeason = DELLIN.DelLineBlockSeasonId
	JOIN  mkt.[InvoiceLines] INVLIN on INVLIN.InvoiceSaleLineIndex = SALLIN.SalesLineIndex
	GROUP BY InvoiceHeaderId,BS.BSProjectId
	)PERFARM on PERFARM.PRFInvoiceHeaderId = HEA.InvoiceIndex

JOIN mkt.[DeliveryNoteHeader] DEL on DEL.DelIndex = InvoiceDelNoteId
CROSS JOIN(Select * from mkt.[_uvMarketStockItemComm] where ProductCode = ''COM-AGENT'')PRD
where InvoiceAgentCommIncl <>0 or InvoiceGross <> 0
--------------------------------------------------------------------
--4. Other Costs on Invoice
--Select * from [UB_UITDRAAI_BDY].dbo._btbLInvoicelines
UNION ALL
Select 
	0 InvoiceLineIndex,InvoiceIndex,InvoiceDate,HEA.InvoiceNo,InvoiceDelNoteId,InvoiceiClientId
	,DelNoteNo	,DelMarketId	
	,BSProjectId DelFarmId	,DelTransporter
	,InvoiceDate SalesDate,NULL DocketNumber,PRD.StockLink SalesStockId,PRD.ProductDescription
	,-1 SalesQty
	
	,-(InvoiceOtherCostsIncl/InvoiceGross*PRFSalesAmnt) GrossSalesAmnt,0 DiscountAmnt
	,-(InvoiceOtherCostsIncl/InvoiceGross*PRFSalesAmnt) SalesAmnt
	
	,-(InvoiceOtherCostsIncl/InvoiceGross*PRFSalesAmnt)*100/(100+PRD.TaxRate) SalesAmntExcl
	,-(InvoiceOtherCostsIncl/InvoiceGross*PRFSalesAmnt) -(-(InvoiceOtherCostsIncl/InvoiceGross*PRFSalesAmnt)*100/(100+PRD.TaxRate)) TaxAmnt

	,PRD.TaxRate,PRD.TTInvId
	,InvoiceEvoExtOrder
from mkt.[InvoiceHeader] HEA 
JOIN 
	(
	Select 
		InvoiceHeaderId PRFInvoiceHeaderId
		,BS.BSProjectId
		,SUM(SalesAmnt)  PRFSalesAmnt
		--Select *
	from mkt.[SalesLines] SALLIN
	JOIN mkt.[DeliveryNoteLines] DELLIN on DELLIN.DelLineIndex = SALLIN.SalesDelLineId
LEFT JOIN [agr].[BlockSeasons] BS ON BS.IdBlockSeason = DELLIN.DelLineBlockSeasonId
	JOIN  mkt.[InvoiceLines] INVLIN on INVLIN.InvoiceSaleLineIndex = SALLIN.SalesLineIndex
	GROUP BY InvoiceHeaderId,BS.BSProjectId
	)PERFARM on PERFARM.PRFInvoiceHeaderId = HEA.InvoiceIndex

JOIN mkt.[DeliveryNoteHeader] DEL on DEL.DelIndex = InvoiceDelNoteId
CROSS JOIN(Select * from mkt.[_uvMarketStockItemComm] where ProductCode = ''COM-OTHER'')PRD
where InvoiceOtherCostsIncl <> 0  or InvoiceGross <> 0
');

    -- Create the invoice-lines view before its header aggregate.
    -- mkt._uvMarketInvoiceHeader
    EXEC(N'CREATE OR ALTER VIEW [mkt].[_uvMarketInvoiceHeader] as

Select
	LIN.InvoiceIndex	,LIN.InvoiceDate	,LIN.InvoiceNo	,LIN.InvoiceDelNoteId	,LIN.InvoiceiClientId
	,DelNoteNo	,DelMarketId	--,DelFarmId
	,DelTransporter
	,SUM(GrossSalesAmnt) GrossSalesAmnt
	,SUM(DiscountAmnt) DiscountAmnt
	,SUM(SalesAmnt) SalesAmntIncl
	,SUM(SalesAmntExcl)	SalesAmntExcl
	,SUM(TaxAmnt) TaxAmnt
	,LIN.InvoiceEvoExtOrder
	,HEA.InvoiceEvoSONumber,HEA.InvoiceEvoInvNumber
from [mkt].[_uvMarketInvoiceLines] LIN
JOIN (Select * from [mkt].[InvoiceHeader]) HEA on HEA.InvoiceIndex = LIN.InvoiceIndex
GROUP BY
	LIN.InvoiceIndex	,LIN.InvoiceDate	,LIN.InvoiceNo	,LIN.InvoiceDelNoteId	,LIN.InvoiceiClientId
	,DelNoteNo	,DelMarketId	--,DelFarmId
	,DelTransporter,LIN.InvoiceEvoExtOrder
	,HEA.InvoiceEvoSONumber,HEA.InvoiceEvoInvNumber
');

    -- mkt._uvMarketProductComm
    EXEC(N'CREATE OR ALTER VIEW [mkt].[_uvMarketStockItemComm] as 
Select DISTINCT 
	STK.StockLink,STK.Code ProductCode,STK.Description_1 ProductDescription,TAX.TaxRate,DET.TTInvID,ItemActive--,WH.Code 
	--,Product	,Variety	,Class	,Mass	,Size	,Brand

from [UB_UITDRAAI_BDY].dbo.StkItem STK 
JOIN (
	Select * from [UB_UITDRAAI_BDY].dbo._etblStockDetails
	) DET on DET.StockID = STK.StockLink
LEFT JOIN (
			Select idGrpTbl,StGroup from [UB_UITDRAAI_BDY].dbo.GrpTbl

			--ORDER BY StGroup
			) GRP on GRP.idGrpTbl = DET.GroupID
JOIN (
	Select * from [UB_UITDRAAI_BDY].dbo.WhseMst where KnownAs = ''Market''
	)WH on WH.WhseLink = DET.WhseID
JOIN [UB_UITDRAAI_BDY].dbo.TaxRate TAX on TAX.idTaxRate = DET.TTInvID
--JOIN (Select * from [dbo].[ProductStockItem]) MSTK on MSTK.ProductEvoStockLink = STK.StockLink

where ItemActive = 1
and StGroup = ''2510-Market Commissi''

');

    -- mkt._uvMarketProductWhse
    EXEC(N'CREATE OR ALTER VIEW  [mkt].[_uvMarketStockItemWhse] as

Select StockLink,ProductCode,ProductDescription	,TaxRate,	TTInvID	,WhseLink	,WhseCode,LastSalesDate,LastSalesPrice

 
from  [mkt].[_uvMarketStockItemWhseBase] MPW
OUTER APPLY
(
Select TOP 1
	DelMarketId,SalesStockId
	,LastSalesDate
	,ROUND(GrossSalesAmnt/(CASE WHEN SalesQty = 0 THEN 1 ELSE SalesQty END),0) LastSalesPrice
	
	--Select *
from mkt._uvDailySalesTotals
WHERE StockLink = SalesStockId and DelMarketId = WhseLink
Order by LastSalesDate DESC
) PRC
--where LastSalesDate is not NULL
');

    -- mkt._uvMarketProductWhseBase
    EXEC(N'CREATE OR ALTER VIEW [mkt].[_uvMarketStockItemWhseBase] as 
Select DISTINCT STK.StockLink,STK.Code ProductCode,STK.Description_1 ProductDescription,TAX.TaxRate,DET.TTInvID,WhseLink,WH.Code WhseCode
from [UB_UITDRAAI_BDY].dbo.StkItem STK 
JOIN (
	Select * from [UB_UITDRAAI_BDY].dbo._etblStockDetails
	) DET on DET.StockID = STK.StockLink
JOIN (
	Select * from [UB_UITDRAAI_BDY].dbo.WhseMst where KnownAs = ''Market''
	)WH on WH.WhseLink = DET.WhseID
JOIN [UB_UITDRAAI_BDY].dbo.TaxRate TAX on TAX.idTaxRate = DET.TTInvID
');

    -- mkt._uvMarketSales
    EXEC(N'



CREATE OR ALTER VIEW [mkt].[_uvMarketSales] as
Select 
	SalesDate
	,AgentAccount+''-''+AgentName Agent
	,DelLineStockId SalesStockId
	,ProductDescription Product
	,STK.Crop AS Crop	,STK.Variety	,STK.Class	,STK.Mass	,STK.Size	,STK.Brand
	,ProjectCode	,ProjectName	,MainProjectCode	,MainProjectName
	,DelNoteNo, DelDate
	,SalesDelLineId
	,AutoSale, DocketNumber
	,SalesQty,SalesPrice ,SalesQty*SalesPrice GrossSalesAmnt
	,SAL.DiscountPercent ,DiscountAmnt 
	,SalesAmnt,NettSalesAmnt, Destroyed
	,DelLinePriceEstimate,SalesLineIndex
	,CASE WHEN InvoiceLineIndex is NULL THEN ''Not Invoiced'' ELSE ''Invoiced'' END as InvStatus
	,CASE WHEN InvoiceLineIndex is NULL THEN ''FALSE'' ELSE ''TRUE'' END as Invoiced
	,InvoiceNo
	,WeightKgPerUnit
	,WeightKgPerUnit*SalesQty WeightKgSold


--Select * 
from mkt.[SalesLines] SAL

--JOIN (
		--Select * from [dbo].[_uvMarketDeliveryNote]
		--)DELLIN on  DELLIN.DelLineIndex = SalesDelLineId
JOIN mkt.DeliveryNoteLines DELLIN on DELLIN.DelLineIndex = SAL.SalesDelLineId
JOIN mkt.DeliveryNoteHeader HEA on HEA.DelIndex = DELLIN.DelHeaderId
JOIN (Select DCLInk, Account AgentAccount, Name AgentName, DiscountPercent, MarketComm+AgentComm CommPercent from mkt.[_uvMarketAgent]) AGENT on AGENT.DCLink = HEA.DeliClientId
JOIN mkt.[_uvMarketStockItem] STK on STK.StockLink = DELLIN.DelLineStockId
JOIN agr.BlockSeasons BS on BS.IdBlockSeason = DELLIN.DelLineBlockSeasonId
JOIN cmn._uvProject P on P.ProjectLink = BS.BSProjectId
LEFT JOIN (
	Select 
	InvoiceLineIndex,InvoiceNo,InvoiceSaleLineIndex
	--Select* 
	from mkt.[InvoiceLines] LINE
	JOIN  (
			Select InvoiceIndex,InvoiceNo from mkt.[InvoiceHeader]
			)HEA on HEA.InvoiceIndex = LINE.InvoiceHeaderId
	)INVLIN on INVLIN.InvoiceSaleLineIndex = SalesLineIndex
');

    -- mkt._uvMarketTransportReport
    EXEC(N'
CREATE OR ALTER VIEW [mkt].[_uvMarketTransportReport] as
Select 
	HEA.DelDate
	,HEA.DelNoteNo
	,TransporterName,TransporterType
	,MarketName Packhouse
	,DEST.DestinationCode Destination
	,ISNULL(HEA.DelTransportCostExcl,0) TransportCostExcl 
	,QTY.TotalWeightDelivered
	,PalletsDelivered

	--,QTY.TotalWeightDelivered/10 _10KgDelivered
	--,QTY.TotalWeightDelivered/1100 PalletsDelivered
	--Select *
from mkt.[DeliveryNoteHeader] HEA
JOIN mkt.[_uvDestination] DEST on DEST.idDestination = HEA.DelDestinationId
JOIN mkt.[_uvMarketTransporter] TRANS on TRANS.TransporterAccount = HEA.DelTransporter
JOIN mkt._uvMarkets PAC on PAC.WhseLink = HEA.DelMarketId
JOIN mkt._uvDelQuantitiesHeader QTY on QTY.DelHeaderId = HEA.DelIndex
');

    -- mkt._uvMarketTrnConsignments
    EXEC(N'

CREATE OR ALTER VIEW [mkt].[_uvMarketTrnConsignments] as
            Select 
		--	DISTINCT 
			ROW_NUMBER() OVER (ORDER BY DelNoteNo, Product, Mass_kg, Class, Size, QtySent) RowNum
			,DelNoteNo, ConsignmentID, Agent, Product, Variety, Size, Class, Mass_kg, TRN.Brand, QtySent
			,SUM(SalesValue )TotalSalesValue,SUM(QtySold )TotalQtySold
			,ROUND(SUM(SalesValue )/(CASE WHEN SUM(QtySold ) = 0 THEN 1 ELSE SUM(QtySold ) END),2) AveragePrice
			,CASE WHEN LINConsignmentID is NULL THEN 0 ELSE 1 END LINConsignmentIDExist
			,CASE WHEN HEADelNoteNo is NULL THEN 0 ELSE 1 END HEADelNoteNoExist
			--,Deleted
			--Select *
            from mkt.MarketDataTrn TRN
            LEFT JOIN (Select Distinct DocketNumber InvDocketNumber from [mkt].[_uvMarketInvoiceLines])INVDEL on INVDEL.InvDocketNumber = TRN.DocketNumber
           LEFT JOIN (Select Distinct ConsignmentID LINConsignmentID from mkt.DeliveryNoteLines)DELLIN on LINConsignmentID = ConsignmentID
		  LEFT JOIN (Select DelNoteNo HEADelNoteNo, DeliClientId from mkt.DeliveryNoteHeader)HEA on HEADelNoteNo = TRN.DelNoteNo
		   where INVDEL.InvDocketNumber is NULL AND Deleted = 0
		   GROUP BY
		   DelNoteNo, ConsignmentID, Agent, Product, Variety, Size, Class, Mass_kg, Brand, QtySent--, Deleted
		   , CASE WHEN LINConsignmentID is NULL THEN 0 ELSE 1 END
		   ,CASE WHEN HEADelNoteNo is NULL THEN 0 ELSE 1 END
');

    -- mkt._uvTransportPOStatus
    EXEC(N'
CREATE OR ALTER VIEW [mkt].[_uvTransportPOStatus] AS
Select 
	DelIndex,DelNoteNo,DelTransporter, TransporterName ,DelTransportCostExcl ,TransportEvoPONumber
	,CASE WHEN DocState = 1 THEN ''Unprocessed''
	WHEN DocState = 3 THEN ''Partially Processed''
	WHEN DocState = 4 THEN ''Processed''
	WHEN DocState = 7 THEN ''Cancelled'' ELSE ''Other'' END as Status
from mkt.[DeliveryNoteHeader] HEA
 JOIN (
		Select 
			TransporterDCLink	,TransporterAccount, TransporterName
		--Select *
		from mkt.[_uvMarketTransporter] 
		where TransporterType = ''External''
			)TRNS ON TRNS.TransporterAccount = DelTransporter
JOIN (
		Select OrderNum,DocState,AccountID from [UB_UITDRAAI_BDY].dbo.InvNum 
		where DocType = 5
		and DocFlag = 1
		) NUM on NUM.OrderNum = HEA.TransportEvoPONumber and NUM.AccountID = TRNS.TransporterDCLink
where DelTransportCostExcl is not NULL
');

    -- mkt._uvViewEntriesPage
    EXEC(N'

CREATE OR ALTER VIEW [mkt].[_uvViewEntriesPage] AS
SELECT 
    HEA.DelIndex,
    HEA.DelDate,
    HEA.DelNoteNo,
    AGENT.AgentName,
    PACK.PackhouseName,
    PRDUNIT.ProjectName,
    HEA.DelQuantityBags AS QtyLoaded,
    ISNULL(SUM(TOT.DelLineTotalTotalQtySold), 0) AS QtySold,
    ISNULL(SUM(TOT.DelLineTotalTotalQtySoldInv), 0) AS QtyInvoiced
FROM mkt.DeliveryNoteHeader HEA
JOIN mkt.DeliveryNoteLines DELLIN 
    ON DELLIN.DelHeaderId = HEA.DelIndex
LEFT JOIN mkt.DeliveryNoteLineTotals TOT 
    ON TOT.DelLineId = DELLIN.DelLineIndex
JOIN (
    SELECT DCLink AS AgentId, Name AS AgentName 
    FROM mkt.[_uvMarketAgent]
) AGENT 
    ON AGENT.AgentId = HEA.DeliClientId
JOIN (
    SELECT WhseLink AS PackhouseLink, PackhouseName 
    FROM mkt.[_uvPackhouses]
) PACK 
    ON PACK.PackhouseLink = HEA.DelMarketId
CROSS APPLY (
    SELECT TOP 1 P.ProjectName
    FROM mkt.DeliveryNoteLines L
    JOIN agr.BlockSeasons BS on BS.IdBlockSeason = L.DelLineBlockSeasonId
    JOIN cmn._uvProject P 
        ON P.ProjectLink = BS.BSProjectId
    WHERE L.DelHeaderId = HEA.DelIndex
    ORDER BY L.DelLineIndex
) PRDUNIT
GROUP BY 
    HEA.DelIndex, HEA.DelDate, HEA.DelNoteNo, 
    AGENT.AgentName, PACK.PackhouseName, 
    PRDUNIT.ProjectName, HEA.DelQuantityBags;');

    -- mkt.MarketDataProductView
    EXEC(N'
CREATE OR ALTER VIEW [mkt].[MarketDataProductView] AS
WITH SupplierRefStripped AS (
    -- Extract the SupplierRef without its first 5 characters
    SELECT 
        ConsignmentID,
        SUBSTRING(SupplierRef, 6, LEN(SupplierRef)) AS StrippedSupplierRef
    FROM 
        mkt.MarketData
),
MatchingDeliveryHeaders AS (
    -- Find matching headers in DeliveryNoteHeader
    SELECT 
        sr.ConsignmentID,
        sr.StrippedSupplierRef,
        dh.DelIndex AS DelHeaderId
    FROM 
        SupplierRefStripped sr
    LEFT JOIN 
        mkt.DeliveryNoteHeader dh
    ON 
        sr.StrippedSupplierRef = dh.DelNoteNo
),
MatchingDeliveryLines AS (
    -- Find all lines for each matching DelHeaderId
    SELECT 
        mdl.ConsignmentID,
        dl.DelLineIndex,
        dl.DelHeaderId,
        dl.DelLineStockId,
        dl.DelLineQuantityBags -- Include DelLineQuantityBags
    FROM 
        MatchingDeliveryHeaders mdl
    LEFT JOIN 
        mkt.DeliveryNoteLines dl
    ON 
        mdl.DelHeaderId = dl.DelHeaderId
),
ProductDescriptions AS (
    -- Get product descriptions by joining the product-related tables
    SELECT 
        ps.DelLineIndex,
        ps.DelHeaderId,
        ps.ConsignmentID,
        C.CropDescription AS CropDesc,
        pw.ProductWeightCode AS WeightDesc,
        pc.ProductClassDescription AS ClassDesc,
        psz.ProductSizeDescription AS SizeDesc,
        V.VarietyDescription AS VarietyDesc,
        -- Adding MarketData columns to compare with
        md.Product AS MarketProduct,
        md.Variety AS MarketVariety,
        -- Extracting first letter of each word in MarketSize
        UPPER(SUBSTRING(md.Size, 1, 1)) + 
        CASE 
            WHEN CHARINDEX('' '', md.Size) > 0 THEN 
                SUBSTRING(md.Size, CHARINDEX('' '', md.Size) + 1, 1)
            ELSE ''''
        END AS MarketSize, 
        md.Class AS MarketClass,
        md.mass_kg AS MassKg,
        md.QtySent, -- Include QtySent
        ps.DelLineQuantityBags -- Include DelLineQuantityBags
    FROM 
        MatchingDeliveryLines ps
    LEFT JOIN 
       mkt.ProductStockItem psi ON ps.DelLineStockId = psi.ProductEvoStockLink
    LEFT JOIN 
        agr.Crop C ON psi.CropId = C.IdCrop
    LEFT JOIN 
        mkt.ProductWeight pw ON psi.ProductWeightIndex = pw.ProductWeightIndex
    LEFT JOIN 
        mkt.ProductClass pc ON psi.ProductClassIndex = pc.ProductClassIndex
    LEFT JOIN 
        mkt.ProductSize psz ON psi.ProductSizeIndex = psz.ProductSizeIndex
    LEFT JOIN 
        agr.Variety V ON psi.VarietyId = V.IdVariety
    LEFT JOIN 
        mkt.MarketData md ON ps.ConsignmentID = md.ConsignmentID
)
SELECT DISTINCT 
    ps.DelLineIndex,
    ps.ConsignmentID
FROM 
    ProductDescriptions ps
WHERE
    ps.CropDesc COLLATE SQL_Latin1_General_CP1_CI_AS = ps.MarketProduct COLLATE SQL_Latin1_General_CP1_CI_AS
    AND ps.WeightDesc = ps.MassKg
    AND ps.ClassDesc COLLATE SQL_Latin1_General_CP1_CI_AS = ps.MarketClass COLLATE SQL_Latin1_General_CP1_CI_AS
    AND ps.SizeDesc COLLATE SQL_Latin1_General_CP1_CI_AS = ps.MarketSize COLLATE SQL_Latin1_General_CP1_CI_AS
    AND ps.VarietyDesc COLLATE SQL_Latin1_General_CP1_CI_AS = ps.MarketVariety COLLATE SQL_Latin1_General_CP1_CI_AS
    -- Add condition to check quantities
    AND ps.QtySent = ps.DelLineQuantityBags;
');

    -- mkt.SIGChangeDelNoteStockItem
    EXEC(N'
CREATE OR ALTER PROCEDURE [mkt].[SIGChangeDelNoteStockItem]
    @LineId INT,
    @NewStockLink VARCHAR(20)
AS
BEGIN
    SET NOCOUNT ON

	DECLARE @DelNoteNo Varchar(20)
	SET @DelNoteNo = (Select DelNoteNo from DeliveryNoteHeader where DelIndex = (Select DelHeaderId from DeliveryNoteLines where DelLineIndex = @LineId))

UPDATE DELLIN SET DelLineStockID = @NewStockLink,DelLineWeightKg = (Select WeightKgPerUnit from _uvMarketStockItem where StockLink = @NewStockLink)*DELLIN.DelLineQuantityBags
from [mkt].[DeliveryNoteLines] DELLIN
JOIN (
		Select * 
		from [mkt].[DeliveryNoteHeader] 
		where DelNoteNo =  @DelNoteNo
		)DELHEA on DELHEA.DelIndex = DELLIN.DelHeaderId
JOIN _uvMarketStockItem PRD on PRD.StockLink = DELLIN.DelLineStockId
where DelLineIndex = @LineId
--Select * from _uvMarketStockItem where ProductCode = @NewStockCode

--Select * from [mkt].[DeliveryNoteHeader]
--where DelNoteNo = ''32417344''

---------------------------------------------------------------------------------------------
--2. Change Stock Item on Sales lines

--Select SALLIN.SalesStockId,DELLIN.DelLineStockId,* 
Update SALLIN SET SalesStockId = DELLIN.DelLineStockId
from SalesLines SALLIN
JOIN DeliveryNoteLines DELLIN on DELLIN.DelLineIndex = SALLIN.SalesDelLineId
--where SALLIN.SalesStockId <>DELLIN.DelLineStockId
where DELLIN.DelLineIndex = @LineId
 
---------------------------------------------------------------------------------------------
--3. Change Stock Item _btblInvoiceLines

--Select LIN.iStockCodeID,SALLIN.SalesStockId,* 
UPDATE LIN SET iStockCodeID = SALLIN.SalesStockId
from [UB_UITDRAAI_BDY].dbo._btblInvoiceLines LIN
JOIN InvoiceLines INVLIN on LIN.uiIDSOrdTxSTInvLineId = INVLIN.InvoiceLineIndex
JOIN SalesLines SALLIN on SALLIN.SalesLineIndex = INVLIN.InvoiceSaleLineIndex
--where LIN.iStockCodeID<>SALLIN.SalesStockId
where SALLIN.SalesDelLineId = @LineId

--Select * from InvoiceLines
---------------------------------------------------------------------------------------------
--4. Change Stock Item PostST
--Select AccountLink,SalesStockId,* 
Update ST SET AccountLink = SALLIN.SalesStockId
from [UB_UITDRAAI_BDY].dbo.PostST ST
JOIN InvoiceLines INVLIN on ST.uiIDSOrdTxSTInvLineId = INVLIN.InvoiceLineIndex
JOIN SalesLines SALLIN on SALLIN.SalesLineIndex = INVLIN.InvoiceSaleLineIndex
where SALLIN.SalesDelLineId = @LineId

---------------------------------------------------------------------------------------------
--5. Recalculate Stock on Hand in Quantities table
--Select StockID,WhseID,QTY.QtyOnHand,UVQTY.QtyOnHand 
Update QTY SET QtyOnHand = UVQTY.QtyOnHand 
from [UB_UITDRAAI_BDY].dbo._etblStockQtys QTY
JOIN [mkt].[_uvQtyOnHand] UVQTY on UVQTY.ONHStockLink = QTY.StockID and  UVQTY.ONHWarehouseID = QTY.WhseID
JOIN(
	Select * from [UB_UITDRAAI_BDY].dbo.StkItem where ServiceItem = 0 and WhseItem = 1
	)STK on STK.StockLink = QTY.StockID 
JOIN (Select * from [UB_UITDRAAI_BDY].dbo.WhseMst where KnownAs = ''Market'')WH on WH.WhseLink = QTY.WhseID
where ROUND(QTY.QtyOnHand,4) <> ROUND(UVQTY.QtyOnHand,4) 

--	Select * from [_uvQtyOnHand]
---------------------------------------------------------------------------------------------
--6. Recalculate QTY on SO in Quantities table
EXEC mkt.[SIGUpdateEvoSOQty]

--7.Recalucate transport cost
EXEC [mkt].[SIGUpdateWeightTransport]
END


');

    -- mkt.SIGChangeProcessedProject
    EXEC(N'CREATE OR ALTER PROCEDURE [mkt].[SIGChangeProcessedProject]
    @DelNoteNo varchar(20),
    @DelLineIndex int,
    @NewBlockSeasonId int
AS
BEGIN
    SET XACT_ABORT ON;
    SET NOCOUNT ON;

    DECLARE @NewProjectId int;
    DECLARE @OldProjectId int;
    DECLARE @DeliveryHeaderId int;

    BEGIN TRY
        BEGIN TRANSACTION;

        SELECT
            @NewProjectId = BS.BSProjectId,
            @OldProjectId = OBS.BSProjectId,
            @DeliveryHeaderId = H.DelIndex
        FROM [mkt].[DeliveryNoteHeader] H
        JOIN [mkt].[DeliveryNoteLines] L WITH (UPDLOCK, HOLDLOCK)
          ON L.DelHeaderId = H.DelIndex
		JOIN agr.BlockSeasons OBS on OBS.IdBlockSeason = L.DelLineBlockSeasonId
        JOIN [agr].[BlockSeasons] BS
          ON BS.IdBlockSeason = @NewBlockSeasonId
        WHERE H.DelNoteNo = @DelNoteNo
          AND L.DelLineIndex = @DelLineIndex;

        IF @DeliveryHeaderId IS NULL OR @NewProjectId IS NULL
            THROW 50006, ''The delivery line or target BlockSeason could not be verified.'', 1;

        UPDATE L
        SET L.DelLineBlockSeasonId = @NewBlockSeasonId
        FROM [mkt].[DeliveryNoteLines] L
        JOIN [mkt].[DeliveryNoteHeader] H
          ON H.DelIndex = L.DelHeaderId
        WHERE H.DelIndex = @DeliveryHeaderId
          AND H.DelNoteNo = @DelNoteNo
          AND L.DelLineIndex = @DelLineIndex;

        IF @@ROWCOUNT <> 1
            THROW 50017, ''The exact delivery line was not updated.'', 1;

        UPDATE EVO
        SET EVO.iLineProjectID = @NewProjectId
        FROM [UB_UITDRAAI_BDY].dbo._btblInvoiceLines EVO
        JOIN [mkt].[InvoiceLines] INVLIN
          ON EVO.uiIDSOrdTxSTInvLineId = INVLIN.InvoiceLineIndex
        JOIN [mkt].[SalesLines] SALLIN
          ON INVLIN.InvoiceSaleLineIndex = SALLIN.SalesLineIndex
        JOIN [mkt].[DeliveryNoteLines] DELLIN
          ON SALLIN.SalesDelLineId = DELLIN.DelLineIndex
        WHERE DELLIN.DelHeaderId = @DeliveryHeaderId
          AND DELLIN.DelLineIndex = @DelLineIndex
          AND EVO.iLineProjectID = @OldProjectId;

        UPDATE EVOGL
        SET EVOGL.Project = @NewProjectId
        FROM [UB_UITDRAAI_BDY].dbo.PostGL EVOGL
        WHERE EVOGL.Order_No IN
        (
            SELECT EVOST.Order_No
            FROM [UB_UITDRAAI_BDY].dbo.PostST EVOST
            JOIN [mkt].[InvoiceLines] INVLIN
              ON EVOST.uiIDSOrdTxSTInvLineId = INVLIN.InvoiceLineIndex
            JOIN [mkt].[SalesLines] SALLIN
              ON INVLIN.InvoiceSaleLineIndex = SALLIN.SalesLineIndex
            JOIN [mkt].[DeliveryNoteLines] DELLIN
              ON SALLIN.SalesDelLineId = DELLIN.DelLineIndex
            WHERE DELLIN.DelHeaderId = @DeliveryHeaderId
              AND DELLIN.DelLineIndex = @DelLineIndex
        )
        AND EVOGL.Project = @OldProjectId;

        UPDATE EVO
        SET EVO.Project = @NewProjectId
        FROM [UB_UITDRAAI_BDY].dbo.PostST EVO
        JOIN [mkt].[InvoiceLines] INVLIN
          ON EVO.uiIDSOrdTxSTInvLineId = INVLIN.InvoiceLineIndex
        JOIN [mkt].[SalesLines] SALLIN
          ON INVLIN.InvoiceSaleLineIndex = SALLIN.SalesLineIndex
        JOIN [mkt].[DeliveryNoteLines] DELLIN
          ON SALLIN.SalesDelLineId = DELLIN.DelLineIndex
        WHERE DELLIN.DelHeaderId = @DeliveryHeaderId
          AND DELLIN.DelLineIndex = @DelLineIndex
          AND EVO.Project = @OldProjectId;

        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF XACT_STATE() <> 0
            ROLLBACK TRANSACTION;
        THROW;
    END CATCH;
END;
');

    -- mkt.SIGCopyImprtFreshlinqTrn
    EXEC(N'
CREATE OR ALTER PROCEDURE mkt.[SIGCopyImprtFreshlinqTrn] as

INSERT INTO mkt.[MarketDataTrn](
Market,	Agent	,Product	,Variety	,Size	,Class	,Container	,Mass_kg	,Count	,DeliveryID	
,ConsignmentID	,SupplierRef,DelNoteNo	,QtySent	,QtyAmendedTo	,QtySold	,DeliveryDate	,DateSold	
,DatePaid	,DocketNumber	,PaymentReference	,MarketAvg	,Price	,SalesValue	
,Brand,ConsignmentNotes, Depletions, Reclassifications
,DateIimeUpdated
)

SElect 
branch Market	,created_at Agent	,commodity Product	,Variety	,Size	,quality Class	,packaging Container	
,LEFT(weight,CHARINDEX(''.'',weight)-1) Mass_kg	
,0 Count	,delivery_note_no DeliveryID	,lot_no ConsignmentID	
,delivery_note_no SupplierRef	,delivery_note_no DelNoteNo
,qty_delivered QtySent	,NULL QtyAmendedTo	,quantity QtySold	,delivery_date DeliveryDate	,sale_date DateSold	,NULL DatePaid	
,DocketNumber	
,'''' PaymentReference	,weighted_average MarketAvg	, Price	,value SalesValue
,Brand,lot_notes ConsignmentNotes, lot_depletions Depletions, reclassifications Reclassifications
,GETDATE() DateTimeUpdated
--Select *
from (
		Select lot_no +''-''+convert (varchar(10),sale_date,20)+''-''+CAST(ROW_NUMBER() OVER (Partition by Lot_No,sale_date Order by sale_date) as varchar) DocketNumber,* 
		--Select *
		from  FreshLinqImport
		--where delivery_note_no = ''21960''

		) IMP
LEFT JOIN (Select DocketNumber TRNDocket from mkt.[MarketDataTrn])TRN on TRNDocket = IMP.DocketNumber
where TRNDocket is NULL
');

    -- mkt.SIGCopyImprtTrn
    EXEC(N'

CREATE OR ALTER PROCEDURE mkt.[SIGCopyImprtTrn] as
INSERT INTO mkt.[MarketDataTrn](
Market,	Agent	,Product	,Variety	,Size	,Class	,Container	,Mass_kg	,Count	,DeliveryID	
,ConsignmentID	,SupplierRef,DelNoteNo	,QtySent	,QtyAmendedTo	,QtySold	,DeliveryDate	,DateSold	
,DatePaid	,DocketNumber	,PaymentReference	,MarketAvg	,Price	,SalesValue	,DateIimeUpdated
)

SElect 
Market	,Agent	,Product	,Variety	,Size	,Class	,Container	,Mass_kg	,Count	,DeliveryID	,ConsignmentID	
,SupplierRef	,SUBSTRING(SupplierRef,6,20) DelNoteNo
,QtySent	,QtyAmendedTo	,QtySold	,DeliveryDate	,DateSold	,DatePaid	,DocketNumber	,PaymentReference	,MarketAvg	,Price	,SalesValue,GETDATE() DateTimeUpdated
from mkt.[MarketData] IMP
LEFT JOIN (Select DocketNumber TRNDocket from mkt.[MarketDataTrn])TRN on TRNDocket = IMP.DocketNumber
where TRNDocket is NULL
');

    -- mkt.SIGCreateBomMasterfiles
    EXEC(N'CREATE OR ALTER PROCEDURE [mkt].[SIGCreateBomMasterfiles] as
------------------------------------------------------------------------------------------------------------------------------------------------------------
--1. Create StkItem in BomMast

INSERT INTO [UB_UITDRAAI_BDY].dbo.BomMast
(BomStockLink	,BomStockCode	,BomDescription	,BomProductionQty	,BomUnitCost	,ThisLevelCost	,DateLastCosted	,bBreakOnGrv	,bBreakAllocCostsbyPerc	,bShowComponentsOnGRV	,bShowAvailAllLevels	,bShowCompOnInv	,bManufWithDefaultWH	,bBreakUpWithDefaultWH	,bAllowOverUnderManufacture	,BomMast_fLeadDays	,BomMast_iBranchID	,BomMast_dCreatedDate	,BomMast_dModifiedDate	,BomMast_iCreatedBranchID	,BomMast_iModifiedBranchID	,BomMast_iCreatedAgentID	,BomMast_iModifiedAgentID	,BomMast_iChangeSetID	,BomMast_Checksum	,bExplodeOnDocument
)

--Select * from [UB_UITDRAAI_BDY].dbo.BomMast MAS where BomStockLink = 6157

Select 
	StockLink BomStockLink
	,STK.Code BomStockCode
,STK.Description_1 BomDescription	,1 BomProductionQty	,NULL BomUnitCost	
,0 ThisLevelCost	,GETDATE() DateLastCosted	,0 bBreakOnGrv	,0 bBreakAllocCostsbyPerc	,0 bShowComponentsOnGRV	,1 bShowAvailAllLevels	,0 bShowCompOnInv	,0 bManufWithDefaultWH	
,0 bBreakUpWithDefaultWH	,0 bAllowOverUnderManufacture	,0 BomMast_fLeadDays	,0 BomMast_iBranchID	,NULL BomMast_dCreatedDate	,NULL BomMast_dModifiedDate	,NULL BomMast_iCreatedBranchID	
,NULL BomMast_iModifiedBranchID	,NULL BomMast_iCreatedAgentID	,NULL BomMast_iModifiedAgentID	,NULL BomMast_iChangeSetID	,NULL BomMast_Checksum	,0 bExplodeOnDocument
from [UB_UITDRAAI_BDY].dbo.StkItem STK 
LEFT JOIN (Select BomStockLink from  [UB_UITDRAAI_BDY].dbo.BomMast)MAS on MAS.BomStockLink = STK.StockLink
where BomStockLink is NULL
and StockLink in 
(
Select 
	PRD1.StockLink
	--,PRD1.ProductCode,ProductDescription,Product,Mass,Brand 
	--,TemplateStockLink,TemplateProductCode,TemplateProductDescription
	--,BomID
	----Select *
from [mkt].[_uvMarketStockItem]  PRD1
OUTER APPLY	(
			Select TOP 1
				StockLink TemplateStockLink,ProductCode TemplateProductCode,ProductDescription TemplateProductDescription
				,PRD2.Crop TemplateCrop
				,Mass TemplateMass
				,Brand TemplateBrand
				,BomStockLink,MAS.BomID
				--Select *
			from [mkt].[_uvMarketStockItem] PRD2
			JOIN  (Select BomID,BomStockLink from [UB_UITDRAAI_BDY].dbo.BomMast)MAS on MAS.BomStockLink = PRD2.StockLink
			where BOMCreated = ''Created''
			and PRD1.Crop = PRD2.Crop
			and PRD1.Mass = PRD2.Mass
			and PRD1.Brand = PRD2.Brand
			and PRD1.StockLink <> PRD2.StockLink
			)TEMPL --on Product = TemplateCrop and Mass =  TemplateMass and Brand = TemplateBrand

where PRD1.BOMCreated = ''Not Created''
and TEMPL.BomID is not NULL

)

------------------------------------------------------------------------------------------------------------------------------------------------------------
--3. Find Possible Templates to be used for same Product Mass & Brand of Current Item
--Select * from _uvBOMTemplates
------------------------------------------------------------------------------------------------------------------------------------------------------------
--3. Create StkItem in BomComp

INSERT INTO [UB_UITDRAAI_BDY].dbo.BomComp
(BomMasterKey	,ComponentStockLink	,ComponentIndex	,ProductionQty	,UnitOfMeasure	,UnitCost	,Description	,DefaultWhseID	,DefaultStockBinLocationID	,fBreakAllocCostPerc	,fOffsetLeadTime	,BomComp_iBranchID	,BomComp_dCreatedDate	,BomComp_dModifiedDate	,BomComp_iCreatedBranchID	,BomComp_iModifiedBranchID	,BomComp_iCreatedAgentID	,BomComp_iModifiedAgentID	,BomComp_iChangeSetID	,BomComp_Checksum	,bUseDefaultBinLevels	,xDefaultAttribute
)

Select 
PRD.BomID  BomMasterKey
,ComponentStockLink	,ComponentIndex	,ProductionQty	,UnitOfMeasure	,UnitCost	,Description	,DefaultWhseID	,DefaultStockBinLocationID	,fBreakAllocCostPerc	,fOffsetLeadTime	,BomComp_iBranchID	,BomComp_dCreatedDate	,BomComp_dModifiedDate	,BomComp_iCreatedBranchID	,BomComp_iModifiedBranchID	,BomComp_iCreatedAgentID	,BomComp_iModifiedAgentID	,BomComp_iChangeSetID	,BomComp_Checksum	,bUseDefaultBinLevels	,xDefaultAttribute

--Select *
from (Select * from _uvMarketStockItem where BOMCreated = ''Not Created'' and BomID is not NULL) PRD
JOIN (Select StockLink,TemplateBomID from _uvBOMTemplates) TEMP on TEMP.StockLink = PRD.StockLink
JOIN (Select * from [UB_UITDRAAI_BDY].dbo.BomComp) COMP on COMP.BomMasterKey = TEMP.TemplateBomID




------------------------------------------------------------------------------------------------------------------------------------------------------------
--3. Update StkItem BomCode = B

--Update [UB_UITDRAAI_BDY].dbo.StkItem SET BomCode = ''B''
--Select BOMCreated,CASE WHEN  PRD.BOMCreated = ''Created''  THEN ''B'' ELSE NULL END NewBomCode,BomCode,*

UPDATE STK SET BomCode = CASE WHEN  PRD.BOMCreated = ''Created''  THEN ''B'' ELSE NULL END
from [UB_UITDRAAI_BDY].dbo.StkItem  STK
JOIN _uvMarketStockItem PRD on PRD.StockLink = STK.StockLink
where PRD.BOMCreated = ''Created''
and BomCode is NULL


');

    -- mkt.SIGCreateEvoStockItem
    EXEC(N'
CREATE OR ALTER PROCEDURE [mkt].[SIGCreateEvoStockItem] as
---------------------------------------------------------------------------------------
--1.Create Transactions in StkItem
INSERT INTO [UB_UITDRAAI_BDY].dbo.StkItem
(Code	,Description_1	,Description_2	,Description_3	,ServiceItem	,ItemActive	,WhseItem	,SerialItem	,DuplicateSN	,StrictSN	,BomCode	,SMtrxCol	,PMtrxCol	,cModel	,cRevision	,cComponent	,dDateReleased	,dStkitemTimeStamp	,iInvSegValue1ID	,iInvSegValue2ID	,iInvSegValue3ID	,iInvSegValue4ID	,iInvSegValue5ID	,iInvSegValue6ID	,iInvSegValue7ID	,cExtDescription	,cSimpleCode	,bCommissionItem	,bLotItem	,iLotStatus	,bLotMustExpire	,iItemCostingMethod	,iEUCommodityID	,iEUSupplementaryUnitID	,fNetMass	,iUOMStockingUnitID	,iUOMDefPurchaseUnitID	,iUOMDefSellUnitID	,fStockGPPercent	,cEachDescription	,cMeasurement	,fBuyLength	,fBuyWidth	,fBuyHeight	,fBuyArea	,fBuyVolume	,cBuyWeight	,cBuyUnit	,fSellLength	,fSellWidth	,fSellHeight	,fSellArea	,fSellVolume	,cSellWeight	,cSellUnit	,bOverrideSell	,bUOMItem	,bDimensionItem	,bVASItem	,bAirtimeItem	,StkItem_iBranchID	,StkItem_dCreatedDate	,StkItem_dModifiedDate	,StkItem_iCreatedBranchID	,StkItem_iModifiedBranchID	,StkItem_iCreatedAgentID	,StkItem_iModifiedAgentID	,StkItem_iChangeSetID	,StkItem_Checksum	,bSyncToSOT	,bImportedServices	,iAttributeGroupID	,xAttribute	,iMajorIndustryCodeID	,ulIIProduct	,ulIIBrand	,ulIIWeight	,ulIIVariety	,ulIIClass	,ulIISize	,ufIIBagTotal	,ufIIPalletTotal
)

--Select * from [UB_UITDRAAI_BDY].dbo.StkItem
Select 
ProductStockItemCode Code
,CRP.CropDescription
+''-''+WEIGH.ProductWeightDescription
+''-''+CLASS.ProductClassDescription
+''-''+SIZE.ProductSizeDescription
+''-''+VAR.VarietyDescription
+''-''+BRND.ProductBrandDescription Description_1
,CRP.CropDescription Description_2	
,WEIGH.ProductWeightDescription+''-''+CLASS.ProductClassDescription+''-''+VAR.VarietyDescription
+''-''+BRND.ProductBrandDescription Description_3	
,0 ServiceItem	,1 ItemActive	,1 WhseItem	,0 SerialItem	,0 DuplicateSN	,1 StrictSN	,NULL BomCode	,0 SMtrxCol	,0 PMtrxCol	,'''' cModel	,'''' cRevision	
,'''' cComponent	,NULL dDateReleased	,NULL dStkitemTimeStamp	,0 iInvSegValue1ID	,0 iInvSegValue2ID	,0 iInvSegValue3ID	,0 iInvSegValue4ID	,0 iInvSegValue5ID	
,0 iInvSegValue6ID	,0 iInvSegValue7ID	
,ProductStockItemDescription  cExtDescription	,ProductStockItemCode cSimpleCode	
,1 bCommissionItem	,0 bLotItem	,0 iLotStatus	,0 bLotMustExpire	,0 iItemCostingMethod	,0 iEUCommodityID	,0 iEUSupplementaryUnitID	,0 fNetMass	
,0 iUOMStockingUnitID	,0 iUOMDefPurchaseUnitID	,0 iUOMDefSellUnitID	,0 fStockGPPercent	,'''' cEachDescription	,'''' cMeasurement	,0 fBuyLength	
,0 fBuyWidth	,0 fBuyHeight	,0 fBuyArea	,0 fBuyVolume	,0 cBuyWeight	,'''' cBuyUnit	,0 fSellLength	,0 fSellWidth	,0 fSellHeight	,0 fSellArea	
,0 fSellVolume	,0 cSellWeight	,'''' cSellUnit	,0 bOverrideSell	,0 bUOMItem	,0 bDimensionItem	,0 bVASItem	,0 bAirtimeItem	,0 StkItem_iBranchID	
,NULL StkItem_dCreatedDate	,NULL StkItem_dModifiedDate	,NULL StkItem_iCreatedBranchID	,NULL StkItem_iModifiedBranchID	,NULL StkItem_iCreatedAgentID	
,NULL StkItem_iModifiedAgentID	,NULL StkItem_iChangeSetID	,NULL StkItem_Checksum	,0 bSyncToSOT	,0 bImportedServices	,0 iAttributeGroupID	
,NULL xAttribute	,0 iMajorIndustryCodeID	
,CRP.CropDescription ulIIProduct	
,BRND.ProductBrandDescription ulIIBrand	
,WEIGH.ProductWeightDescription ulIIWeight	,VAR.VarietyDescription ulIIVariety	
,CLASS.ProductClassDescription ulIIClass	,SIZE.ProductSizeDescription ulIISize	
,1 ufIIBagTotal	,110 ufIIPalletTotal

--Select *
FROM [mkt].[ProductStockItem] ZZ
JOIN agr.Crop CRP on CRP.IdCrop = ZZ.CropId
JOIN [mkt].[ProductWeight] WEIGH on WEIGH.ProductWeightIndex = ZZ.ProductWeightIndex
JOIN [mkt].[ProductClass] CLASS on CLASS.ProductClassIndex = ZZ.ProductClassIndex
JOIN [mkt].[ProductSize] SIZE on SIZE.ProductSizeIndex = ZZ.ProductSizeIndex
JOIN agr.Variety VAR on VAR.IdVariety = ZZ.VarietyId
JOIN  [mkt].[ProductBrand] BRND on BRND.ProductBrandIndex = ZZ.ProductBrandIndex
LEFT JOIN (Select Code from  [UB_UITDRAAI_BDY].dbo.StkItem) STK on STK.Code = ZZ.ProductStockItemCode
LEFT JOIN (Select StockLink from  [UB_UITDRAAI_BDY].dbo.StkItem) STK2 on StockLink = ZZ.ProductEvoStockLink 
where STK.Code is NULL
and STK2.StockLink is NULL

---------------------------------------------------------------------------------------
--2.Update [mkt].[ProductStockItem] with StockLink

--Select ProductEvoStockLink , StockLink,* 
Update ZZ SET ProductEvoStockLink = StockLink,ProductStockItemDescription = STK.Description_1
from [mkt].[ProductStockItem] ZZ
JOIN (Select StockLink,Code,Description_1 from [UB_UITDRAAI_BDY].dbo.StkItem) STK on STK.Code = ZZ.ProductStockItemCode
--Select * from ProductStockItem
---------------------------------------------------------------------------------------
--3.Create _etblStockDetails
INSERT INTO [UB_UITDRAAI_BDY].dbo._etblStockDetails (StockID	,WhseID	,GroupID	,BuyingAgentID	,ItemCategoryID	,TTInvID	,TTCrnID	,TTGrvID	,TTRtsID	,PackCodeID	,AllowNegStock	,ReorderLevel	,ReorderQty	,MinLevel	,MaxLevel	,LeadDays	,_etblStockDetails_iBranchID	,_etblStockDetails_dCreatedDate	,_etblStockDetails_dModifiedDate	,_etblStockDetails_iCreatedBranchID	,_etblStockDetails_iModifiedBranchID	,_etblStockDetails_iCreatedAgentID	,_etblStockDetails_iModifiedAgentID	,_etblStockDetails_iChangeSetID	,_etblStockDetails_Checksum	,BarcodeID	,iDefaultSalesBinID	,iDefaultPurchasesBinID
)

--Select * from [UB_UITDRAAI_BDY].dbo._etblStockDetails
SELECT 
StockLink StockID	
,WhseLink WhseID	,idGrpTbl GroupID	,0 BuyingAgentID	,0 ItemCategoryID	
,ProductOutputidTaxRate TTInvID	,ProductOutputidTaxRate TTCrnID	
,ProductInputidTaxRate TTGrvID	,ProductInputidTaxRate TTRtsID	,0 PackCodeID	,0 AllowNegStock	,0 ReorderLevel	
,0 ReorderQty	,0 MinLevel	,0 MaxLevel	,0 LeadDays	,0 _etblStockDetails_iBranchID	,NULL _etblStockDetails_dCreatedDate	
,NULL _etblStockDetails_dModifiedDate	,NULL _etblStockDetails_iCreatedBranchID	,NULL _etblStockDetails_iModifiedBranchID	
,NULL _etblStockDetails_iCreatedAgentID	,NULL _etblStockDetails_iModifiedAgentID	,NULL _etblStockDetails_iChangeSetID	
,NULL _etblStockDetails_Checksum	,0 BarcodeID	,NULL iDefaultSalesBinID	,NULL iDefaultPurchasesBinID
--Select *
from [UB_UITDRAAI_BDY].dbo.StkItem STK
LEFT JOIN (Select StockID from [UB_UITDRAAI_BDY].dbo._etblStockDetails)DET on DET.StockID = STK.StockLink
CROSS JOIN (
			SELECT -1 WhseLink
			Union ALL
			Select WhseLink
			from [UB_UITDRAAI_BDY].dbo.WhseMst
			WHERE KnownAs in (''Master Warehouse'',''Market'')
			)WH
CROSS JOIN (
				Select idGrpTbl 
				--Select *
				from [UB_UITDRAAI_BDY].dbo.GrpTbl where StGroup in ( ''1000-Product Sales'',''1000-Sales'')
				)GRP
JOIN [mkt].[ProductStockItem] ZZ on ProductEvoStockLink = STK.StockLink
where DET.StockID is NULL

Update STK SET Crop = CropDescription,Variety = VarietyDescription,Class = ProductClassDescription,Mass = ProductWeightDescription,Size = ProductSizeDescription,Brand = ProductBrandDescription
--Select *
from [mkt].[ProductStockItem] STK
LEFT JOIN agr.Crop CRP on STK.CropId = CRP.IdCrop
LEFT JOIN [mkt].[ProductWeight] WEI on STK.ProductWeightIndex = WEI.ProductWeightIndex
LEFT JOIN [mkt].[ProductClass] CLS on STK.ProductClassIndex = CLS.ProductClassIndex
LEFT JOIN mkt.[ProductSize] SIZ on STK.ProductSizeIndex = SIZ.ProductSizeIndex
LEFT JOIN agr.Variety VAR on STK.VarietyId = VAR.IdVariety
LEFT JOIN [mkt].[ProductBrand] BRN on STK.ProductBrandIndex = BRN.ProductBrandIndex
WHERE ISNULL(Crop,'''')<>CRP.CropDescription
OR ISNULL(Variety,'''')<>VAR.VarietyDescription	
OR ISNULL(Class,'''')	<> ProductClassDescription
OR ISNULL(Mass,'''') <> ProductWeightDescription
OR ISNULL(Class,'''')	<> ProductClassDescription
OR ISNULL(Size,'''') <> ProductSizeDescription
OR ISNULL(Brand,'''') <> ProductBrandDescription
');

    -- mkt.SIGCreateSalesFromTrn
    EXEC(N'
CREATE OR ALTER PROCEDURE [mkt].[SIGCreateSalesFromTrn] as
INSERT INTO SalesLines(SalesDate	,SalesDelLineId	,SalesStockId	,SalesQty	,SalesPrice	
,GrossSalesAmnt,DiscountPercent,DiscountAmnt
,SalesAmnt	,DateCreated	,AutoSale	,DocketNumber
,SalesAgentComPercent ,SalesMarketComPercent,NettSalesAmnt
,PackagingCost

)

Select  

TRN.DateSold SalesDate	,DNLIN.DelLineIndex SalesDelLineId	,DelLineStockId SalesStockId,QtySold SalesQty
,TRN.Price SalesPrice
,SalesValue SalesAmnt,0 DiscountPercent,0 DiscountAmnt
,SalesValue SalesAmnt,GETDATE() DateCreated,1 AutoSale	,TRN.DocketNumber
,AGENT.AgentComm SalesAgentComPercent
,AGENT.MarketComm SalesMarketComPercent
,SalesValue-(SalesValue*(AGENT.AgentComm+AGENT.MarketComm)/100) NettSalesAmnt
,ISNULL(AverageCost,0)*QtySold PackagingCost
--,100 	,1000 	,45707.4385789699	,JOH-150800737-04Z DocketNumber
--Select * 
from [mkt].[MarketDataTrn] TRN
JOIN  [mkt].[DeliveryNoteLines]DNLIN on DNLIN.ConsignmentID = TRN.ConsignmentID
JOIN DeliveryNoteHeader DELHEA on DELHEA.DelIndex = DNLIN.DelHeaderId
Join _uvMarketAgent AGENT on AGENT.DCLink = DELHEA.DeliClientId
JOIN (Select StockLink,AverageCost from [mkt].[_uvMarketStockItem])PROD on PROD.StockLink = DNLIN.DelLineStockId
--LEFT JOIN (Select ISNULL(DocketNumber,'''') SLINDocketNumber from SalesLines) SLIN on SLIN.SLINDocketNumber = TRN.DocketNumber
--where SLINDocketNumber is NULL
where not EXISTS 
		( Select DocketNumber SALDocket 
		from SalesLines SALLIN 
		where SALLIN.DocketNumber = TRN.DocketNumber
		or  SALLIN.SalesDelLineId = DNLIN.DelLineIndex
		AND SALLIN.AutoSale = 0
		)
and TRN.Deleted = 0
--2025-06-27:Exclude Delivery Lines with manual sales on it
--AND NOT EXISTS (
--    SELECT 1
--    FROM mkt.SalesLines SL
--    WHERE SL.SalesDelLineId = DNLIN.DelLineIndex
--        AND SL.AutoSale = 0
--)
and DateSold > DATEADD(MONTH,-1,GETDATE())



--Select DATEADD(MONTH,-1,GETDATE())
');

    -- mkt.SIGCreateSalesOrder
    EXEC(N'

CREATE OR ALTER PROCEDURE [mkt].[SIGCreateSalesOrder] as
----------------------------------------------------------------------------------------------
--1. Create EvoExternal Order

--Select InvoiceEvoExtOrder,InvoiceDelNoteNo+''-''+InvoiceNo,* 
UPDATE HEA SET InvoiceEvoExtOrder = ISNULL(InvoiceDelNoteNo+''-''+InvoiceNo,'''')
from 
[mkt].[InvoiceHeader] HEA
where  ISNULL(InvoiceEvoExtOrder,'''')<>InvoiceDelNoteNo+''-''+InvoiceNo


----------------------------------------------------------------------------------------------
--2. Update SalesLines Stock ID to DelLine Stock ID where delivery note was edited
--Select SalesStockId,DelLineStockId,* 
UPDATE SAL SET SalesStockId = DelLineStockId
from [mkt].[SalesLines]SAL
JOIN (
		Select DelLineIndex,DelLineStockId
		from [mkt].[DeliveryNoteLines]
		)DEL on DEL.DelLineIndex = SalesDelLineId
where SalesStockId <> DelLineStockId

----------------------------------------------------------------------------------------------
--3. Update [InvoiceHeader] with Evo SO Number where  SO no longer exist


UPDATE HEA SET InvoiceEvoSONumber = OrderNum
--Select InvoiceEvoSONumber,* 
from [mkt].[InvoiceHeader] HEA
LEFT JOIN (
		Select ExtOrderNum,DocState,OrderNum--,* 
		from [UB_UITDRAAI_BDY].dbo.InvNum NUM
		--where ExtOrderNum like ''%32394159-2%''
		)ZZ on ZZ.OrderNum = InvoiceEvoSONumber
where OrderNum is NULL

----------------------------------------------------------------------------------------------
--4. Create InvNum 
INSERT INTO [UB_UITDRAAI_BDY].dbo.InvNum (DocType	,DocVersion	,DocState	,DocFlag	,OrigDocID	,InvNumber	,GrvNumber	,GrvID	,AccountID	,Description	,InvDate	,OrderDate	,DueDate	,DeliveryDate	,TaxInclusive	,Email_Sent	,Address1	,Address2	,Address3	,Address4	,Address5	,Address6	,PAddress1	,PAddress2	,PAddress3	,PAddress4	,PAddress5	,PAddress6	,DelMethodID	,DocRepID	,OrderNum	,DeliveryNote	,InvDisc	,InvDiscReasonID	,Message1	,Message2	,Message3	,ProjectID	,TillID	,POSAmntTendered	,POSChange	,GrvSplitFixedCost	,GrvSplitFixedAmnt	,OrderStatusID	,OrderPriorityID	,ExtOrderNum	,ForeignCurrencyID	,InvDiscAmnt	,InvDiscAmntEx	,InvTotExclDEx	,InvTotTaxDEx	,InvTotInclDEx	,InvTotExcl	,InvTotTax	,InvTotIncl	,OrdDiscAmnt	,OrdDiscAmntEx	,OrdTotExclDEx	,OrdTotTaxDEx	,OrdTotInclDEx	,OrdTotExcl	,OrdTotTax	,OrdTotIncl	,bUseFixedPrices	,iDocPrinted	,iINVNUMAgentID	,fExchangeRate	,fGrvSplitFixedAmntForeign	,fInvDiscAmntForeign	,fInvDiscAmntExForeign	,fInvTotExclDExForeign	,fInvTotTaxDExForeign	,fInvTotInclDExForeign	,fInvTotExclForeign	,fInvTotTaxForeign	,fInvTotInclForeign	,fOrdDiscAmntForeign	,fOrdDiscAmntExForeign	,fOrdTotExclDExForeign	,fOrdTotTaxDExForeign	,fOrdTotInclDExForeign	,fOrdTotExclForeign	,fOrdTotTaxForeign	,fOrdTotInclForeign	,cTaxNumber	,cAccountName	,iProspectID	,iOpportunityID	,InvTotRounding	,OrdTotRounding	,fInvTotForeignRounding	,fOrdTotForeignRounding	,bInvRounding	,iInvSettlementTermsID	,cSettlementTermInvMsg	,iOrderCancelReasonID	,iLinkedDocID	,bLinkedTemplate	,InvTotInclExRounding	,OrdTotInclExRounding	,fInvTotInclForeignExRounding	,fOrdTotInclForeignExRounding	,iEUNoTCID	,iPOAuthStatus	,iPOIncidentID	,iSupervisorID	,iMergedDocID	,iDocEmailed	,fDepositAmountForeign	,fRefundAmount	,bTaxPerLine	,fDepositAmountTotal	,fDepositAmountUnallocated	,fDepositAmountNew	,fDepositAmountTotalForeign	,fDepositAmountUnallocatedForeign	,fRefundAmountForeign	,KeepAsideCollectionDate	,KeepAsideExpiryDate	,cContact	,cTelephone	,cFax	,cEmail	,cCellular	,imgOrderSignature	,iInsuranceState	,cAuthorisedBy	,cClaimNumber	,cPolicyNumber	,dIncidentDate	,cExcessAccName	,cExcessAccCont1	,cExcessAccCont2	,fExcessAmt	,fExcessPct	,fExcessExclusive	,fExcessInclusive	,fExcessTax	,fAddChargeExclusive	,fAddChargeTax	,fAddChargeInclusive	,fAddChargeExclusiveForeign	,fAddChargeTaxForeign	,fAddChargeInclusiveForeign	,fOrdAddChargeExclusive	,fOrdAddChargeTax	,fOrdAddChargeInclusive	,fOrdAddChargeExclusiveForeign	,fOrdAddChargeTaxForeign	,fOrdAddChargeInclusiveForeign	,iInvoiceSplitDocID	,cGIVNumber	,bIsDCOrder	,iDCBranchID	,iSalesBranchID	,InvNum_iBranchID	,InvNum_dCreatedDate	,InvNum_dModifiedDate	,InvNum_iCreatedBranchID	,InvNum_iModifiedBranchID	,InvNum_iCreatedAgentID	,InvNum_iModifiedAgentID	,InvNum_iChangeSetID	,InvNum_Checksum	,bIDFProccessed	,iImportDeclarationID	,bSBSI	,cPermitNumber	,iStateID	,iCancellationReasonID	,cDPOrdServiceTaskNo	,cDSOrdServiceTaskNo	,cDCrnServiceTaskNo	,cDSMExtOrderNum	,cHash	,cRevenueIntegration	--,cQuoteNum
)
Select 
4 DocType	,1 DocVersion	,1 DocState	,0 DocFlag	,0 OrigDocID	,'''' InvNumber	,'''' GrvNumber	,0 GrvID	
,InvoiceiClientID AccountID	
,DelNoteNo+'' Invoice ''+InvoiceNo Description	
,InvoiceDate InvDate	,InvoiceDate OrderDate	,InvoiceDate DueDate	,InvoiceDate DeliveryDate	,0 TaxInclusive	,1 Email_Sent	
,Physical1 Address1	,Physical2 Address2	,Physical3 Address3	,Physical4 Address4	,Physical5 Address5	,PhysicalPC Address6	
,Post1 PAddress1	,Post2 PAddress2	,Post3 PAddress3	,Post4 PAddress4	,Post5 PAddress5	,PostPC PAddress6	
,0 DelMethodID	,0 DocRepID	
,OrderPrefix+ RIGHT(''000000000000000''+CAST(NextCustNo-1+RowNum AS VARCHAR),CNoPadLgth ) OrderNum	
,'''' DeliveryNote	,0 InvDisc	,0 InvDiscReasonID	,'''' Message1	,'''' Message2	,'''' Message3	
,DelFarmId ProjectID	,0 TillID	,0 POSAmntTendered	,0 POSChange	,0 GrvSplitFixedCost	,0 GrvSplitFixedAmnt	,0 OrderStatusID	
,4 OrderPriorityID	
,InvoiceEvoExtOrder ExtOrderNum	,0 ForeignCurrencyID	,0 InvDiscAmnt	,0 InvDiscAmntEx	
,SalesAmntExcl InvTotExclDEx	,TaxAmnt InvTotTaxDEx	,SalesAmntIncl InvTotInclDEx	,SalesAmntExcl InvTotExcl	,TaxAmnt InvTotTax	
,SalesAmntIncl InvTotIncl	,0 OrdDiscAmnt	,0 OrdDiscAmntEx	,SalesAmntExcl OrdTotExclDEx	,TaxAmnt OrdTotTaxDEx	,SalesAmntIncl OrdTotInclDEx	
,SalesAmntExcl OrdTotExcl	,TaxAmnt OrdTotTax	,SalesAmntIncl OrdTotIncl	,0 bUseFixedPrices	,NULL iDocPrinted	,1 iINVNUMAgentID	,0 fExchangeRate	
,0 fGrvSplitFixedAmntForeign	,0 fInvDiscAmntForeign	,0 fInvDiscAmntExForeign	,0 fInvTotExclDExForeign	,0 fInvTotTaxDExForeign	
,0 fInvTotInclDExForeign	,0 fInvTotExclForeign	,0 fInvTotTaxForeign	,0 fInvTotInclForeign	,0 fOrdDiscAmntForeign	,0 fOrdDiscAmntExForeign	
,0 fOrdTotExclDExForeign	,0 fOrdTotTaxDExForeign	,0 fOrdTotInclDExForeign	,0 fOrdTotExclForeign	,0 fOrdTotTaxForeign	,0 fOrdTotInclForeign	
,Tax_Number cTaxNumber	,Name cAccountName	,0 iProspectID	,0 iOpportunityID	,0 InvTotRounding	,0 OrdTotRounding	,0 fInvTotForeignRounding	
,0 fOrdTotForeignRounding	,1 bInvRounding	,0 iInvSettlementTermsID	,NULL cSettlementTermInvMsg	,0 iOrderCancelReasonID	,4 iLinkedDocID	
,0 bLinkedTemplate	,SalesAmntIncl InvTotInclExRounding	,SalesAmntIncl OrdTotInclExRounding	,0 fInvTotInclForeignExRounding	,0 fOrdTotInclForeignExRounding	
,0 iEUNoTCID	,0 iPOAuthStatus	,0 iPOIncidentID	,0 iSupervisorID	,0 iMergedDocID	,0 iDocEmailed	,NULL fDepositAmountForeign	,NULL fRefundAmount	
,1 bTaxPerLine	,0 fDepositAmountTotal	,0 fDepositAmountUnallocated	,0 fDepositAmountNew	,NULL fDepositAmountTotalForeign	
,NULL fDepositAmountUnallocatedForeign	,NULL fRefundAmountForeign	,NULL KeepAsideCollectionDate	,NULL KeepAsideExpiryDate	
,'''' cContact	,'''' cTelephone	,'''' cFax	,EMail cEmail	,'''' cCellular	,NULL imgOrderSignature	,0 iInsuranceState	,'''' cAuthorisedBy	
,'''' cClaimNumber	,'''' cPolicyNumber	,NULL dIncidentDate	,'''' cExcessAccName	,'''' cExcessAccCont1	,'''' cExcessAccCont2	,0 fExcessAmt	,0 fExcessPct	
,0 fExcessExclusive	,0 fExcessInclusive	,0 fExcessTax	,0 fAddChargeExclusive	,0 fAddChargeTax	,0 fAddChargeInclusive	,0 fAddChargeExclusiveForeign	
,0 fAddChargeTaxForeign	,0 fAddChargeInclusiveForeign	,0 fOrdAddChargeExclusive	,0 fOrdAddChargeTax	,0 fOrdAddChargeInclusive	
,0 fOrdAddChargeExclusiveForeign	,0 fOrdAddChargeTaxForeign	,0 fOrdAddChargeInclusiveForeign	,0 iInvoiceSplitDocID	,'''' cGIVNumber	,0 bIsDCOrder	
,0 iDCBranchID	,0 iSalesBranchID	,0 InvNum_iBranchID	,NULL InvNum_dCreatedDate	,NULL InvNum_dModifiedDate	,NULL InvNum_iCreatedBranchID	
,NULL InvNum_iModifiedBranchID	,NULL InvNum_iCreatedAgentID	,NULL InvNum_iModifiedAgentID	,NULL InvNum_iChangeSetID	,NULL InvNum_Checksum	
,0 bIDFProccessed	,0 iImportDeclarationID	,0 bSBSI	,'''' cPermitNumber	,0 iStateID	,NULL iCancellationReasonID	,NULL cDPOrdServiceTaskNo	
,NULL cDSOrdServiceTaskNo	,NULL cDCrnServiceTaskNo	,NULL cDSMExtOrderNum	,NULL cHash	,NULL cRevenueIntegration	--,'''' cQuoteNum

--SalesAmntIncl	SalesAmntExcl	TaxAmnt

--Select * from InvNum

--,
--Select OrderPrefix+ RIGHT(''000000000000000''+CAST(NextCustNo-1+RowNum AS VARCHAR),CNoPadLgth ) OrderNum,*
--Select *
FROM
(
Select ROW_NUMBER() OVER (ORDER BY InvoiceIndex) RowNum,* from 
	(
	Select 
	InvoiceIndex	,InvoiceDate	,InvoiceNo	,InvoiceDelNoteId	,InvoiceiClientId	
	,DelNoteNo	
	--,DelMarketId	
	--,DelFarmId	
	--,DelTransporter	
	,GrossSalesAmnt	,DiscountAmnt	,SalesAmntIncl	,SalesAmntExcl	,TaxAmnt,InvoiceEvoExtOrder,InvoiceEvoSoNumber
	--Select *
	from [mkt].[_uvMarketInvoiceHeader]
	) HEA

LEFT JOIN (
		Select DelIndex	,DelDate	--,DelNoteNo	
		,DeliClientId	,DelMarketId	,DelFarmId	,DelTransporter	,DelPalletsOut	,DelPalletsIn	,DelQuantityBags	,DelTransportCostExcl	,TransportEvoPONumber
 		from [mkt].[DeliveryNoteHeader]
		)DEL on DEL.DelIndex = HEA.InvoiceDelNoteId
--JOIN (Select * from Project)PROJ on PROJ.ProjectLink = DEL.DelFarmId
JOIN (Select * from [UB_UITDRAAI_BDY].dbo.Client) CL on CL.DCLink = InvoiceiClientId 
CROSS JOIN (
	Select 
	OrderPrefix,NextCustNo,CNoPadLgth 
	--,RIGHT(''000000000000000''+CAST(NextCustNo AS VARCHAR),CNoPadLgth )
	from [UB_UITDRAAI_BDY].dbo.OrdersDf
	where iModule = 0
	)ORD
--LEFT JOIN (Select ExtOrderNum from [UB_UITDRAAI_BDY].dbo.InvNum) NUM on NUM.ExtOrderNum = HEA.DelNoteNo+''-''+HEA.InvoiceNo
--where HEA.InvoiceEvoExtOrder not in (Select Distinct ExtOrderNum from [UB_UITDRAAI_BDY].dbo.InvNum where DocType = 4 )
where InvoiceEvoSoNumber is NULL
)ZZZ

--and HEA.DelNoteNo = ''21962''

--Select * from InvNum

--where DocType = 4 and DocState = 1
---------------------------------------------------------------------------------------------------
--5. Update Next SO Number 

--Select NextCustNo,MaxOrderNo+1 ,*
Update DF SET NextCustNo = MaxOrderNo+1
from [UB_UITDRAAI_BDY].dbo.OrdersDf DF
CROSS JOIN
(
Select --OrderNum ,
MAX(
    CONVERT(INT,
        SUBSTRING(
            OrderNum,
            PATINDEX(''%[0-9]%'', OrderNum),
            PATINDEX(
                ''%[^0-9]%'',
                SUBSTRING(OrderNum, PATINDEX(''%[0-9]%'', OrderNum), LEN(OrderNum))
                + '' ''
            ) - 1
        )
    ) 
)	AS MaxOrderNo
from [UB_UITDRAAI_BDY].dbo.InvNum
where DocType = 4
and DocState in (1,2,4)
and InvDate >= ''2025-02-07''

)ZZ
where iModule = 0


----------------------------------------------------------------------------------------------
--6. Create _btbInvoiceLines
INSERT INTO [UB_UITDRAAI_BDY].dbo._btblInvoiceLines (iInvoiceID	,iOrigLineID	,iGrvLineID	,iLineDocketMode	,cDescription	,iUnitsOfMeasureStockingID	,iUnitsOfMeasureCategoryID	,iUnitsOfMeasureID	,fQuantity	,fQtyChange	,fQtyToProcess	,fQtyLastProcess	,fQtyProcessed	,fQtyReserved	,fQtyReservedChange	,cLineNotes	,fUnitPriceExcl	,fUnitPriceIncl	,iUnitPriceOverrideReasonID	,fUnitCost	,fLineDiscount	,iLineDiscountReasonID	,iReturnReasonID	,fTaxRate	,bIsSerialItem	,bIsWhseItem	,fAddCost	,cTradeinItem	,iStockCodeID	,iJobID	,iWarehouseID	,iTaxTypeID	,iPriceListNameID	,fQuantityLineTotIncl	,fQuantityLineTotExcl	,fQuantityLineTotInclNoDisc	,fQuantityLineTotExclNoDisc	,fQuantityLineTaxAmount	,fQuantityLineTaxAmountNoDisc	,fQtyChangeLineTotIncl	,fQtyChangeLineTotExcl	,fQtyChangeLineTotInclNoDisc	,fQtyChangeLineTotExclNoDisc	,fQtyChangeLineTaxAmount	,fQtyChangeLineTaxAmountNoDisc	,fQtyToProcessLineTotIncl	,fQtyToProcessLineTotExcl	,fQtyToProcessLineTotInclNoDisc	,fQtyToProcessLineTotExclNoDisc	,fQtyToProcessLineTaxAmount	,fQtyToProcessLineTaxAmountNoDisc	,fQtyLastProcessLineTotIncl	,fQtyLastProcessLineTotExcl	,fQtyLastProcessLineTotInclNoDisc	,fQtyLastProcessLineTotExclNoDisc	,fQtyLastProcessLineTaxAmount	,fQtyLastProcessLineTaxAmountNoDisc	,fQtyProcessedLineTotIncl	,fQtyProcessedLineTotExcl	,fQtyProcessedLineTotInclNoDisc	,fQtyProcessedLineTotExclNoDisc	,fQtyProcessedLineTaxAmount	,fQtyProcessedLineTaxAmountNoDisc	,fUnitPriceExclForeign	,fUnitPriceInclForeign	,fUnitCostForeign	,fAddCostForeign	,fQuantityLineTotInclForeign	,fQuantityLineTotExclForeign	,fQuantityLineTotInclNoDiscForeign	,fQuantityLineTotExclNoDiscForeign	,fQuantityLineTaxAmountForeign	,fQuantityLineTaxAmountNoDiscForeign	,fQtyChangeLineTotInclForeign	,fQtyChangeLineTotExclForeign	,fQtyChangeLineTotInclNoDiscForeign	,fQtyChangeLineTotExclNoDiscForeign	,fQtyChangeLineTaxAmountForeign	,fQtyChangeLineTaxAmountNoDiscForeign	,fQtyToProcessLineTotInclForeign	,fQtyToProcessLineTotExclForeign	,fQtyToProcessLineTotInclNoDiscForeign	,fQtyToProcessLineTotExclNoDiscForeign	,fQtyToProcessLineTaxAmountForeign	,fQtyToProcessLineTaxAmountNoDiscForeign	,fQtyLastProcessLineTotInclForeign	,fQtyLastProcessLineTotExclForeign	,fQtyLastProcessLineTotInclNoDiscForeign	,fQtyLastProcessLineTotExclNoDiscForeign	,fQtyLastProcessLineTaxAmountForeign	,fQtyLastProcessLineTaxAmountNoDiscForeign	,fQtyProcessedLineTotInclForeign	,fQtyProcessedLineTotExclForeign	,fQtyProcessedLineTotInclNoDiscForeign	,fQtyProcessedLineTotExclNoDiscForeign	,fQtyProcessedLineTaxAmountForeign	,fQtyProcessedLineTaxAmountNoDiscForeign	,iLineRepID	,iLineProjectID	,iLedgerAccountID	,iModule	,bChargeCom	,bIsLotItem	,iMFPID	,iLineID	,iLinkedLineID	,fQtyLinkedUsed	,fUnitPriceInclOrig	,fUnitPriceExclOrig	,fUnitPriceInclForeignOrig	,fUnitPriceExclForeignOrig	,iDeliveryMethodID	,fQtyDeliver	,dDeliveryDate	,iDeliveryStatus	,fQtyForDelivery	,bPromotionApplied	,fPromotionPriceExcl	,fPromotionPriceIncl	,cPromotionCode	,iSOLinkedPOLineID	,fLength	,fWidth	,fHeight	,iPieces	,iPiecesToProcess	,iPiecesLastProcess	,iPiecesProcessed	,iPiecesReserved	,iPiecesDeliver	,iPiecesForDelivery	,fQuantityUR	,fQtyChangeUR	,fQtyToProcessUR	,fQtyLastProcessUR	,fQtyProcessedUR	,fQtyReservedUR	,fQtyReservedChangeUR	,fQtyDeliverUR	,fQtyForDeliveryUR	,fQtyLinkedUsedUR	,iPiecesLinkedUsed	,iSalesWhseID	,_btblInvoiceLines_iBranchID	,_btblInvoiceLines_dCreatedDate	,_btblInvoiceLines_dModifiedDate	,_btblInvoiceLines_iCreatedBranchID	,_btblInvoiceLines_iModifiedBranchID	,_btblInvoiceLines_iCreatedAgentID	,_btblInvoiceLines_iModifiedAgentID	,_btblInvoiceLines_iChangeSetID	,_btblInvoiceLines_Checksum	,bReverseChargeApplied	,iMajorIndustryCodeID	,iCancellationReasonID	,fRecommendedRetailPrice	,ulIDInvTxSTActivity	,ulIDInvTxSTCostCentre	,ubIDInvTxSTNonEligible	,ufIDInvTxSTOdoHour	,ulIDInvTxSTImplement	,ufIDInvTxSTPumpEnd	,ulIDInvTxSTPumpNo	,ufIDInvTxSTRate	,ufIDInvTxSTPumpStart	,ucIDInvTxSTImplementCode	,ufIDInvTxSTImplementRate	,ufIDInvTxSTKmHours	,iSelectedBarcodeID
,uiIDSOrdTxSTInvLineId
)


Select 
NUM.AutoIndex iInvoiceID	,0 iOrigLineID	,0 iGrvLineID	,NULL iLineDocketMode	
,ProductDescription cDescription	,0 iUnitsOfMeasureStockingID	,0 iUnitsOfMeasureCategoryID	,0 iUnitsOfMeasureID	
,SalesQty fQuantity	,SalesQty fQtyChange	,SalesQty fQtyToProcess	,0 fQtyLastProcess	,0 fQtyProcessed	,0 fQtyReserved	,0 fQtyReservedChange	
,'''' cLineNotes	
,PriceExcl fUnitPriceExcl	,PriceIncl	 fUnitPriceIncl	,NULL iUnitPriceOverrideReasonID	,0 fUnitCost	
,DiscountPercent fLineDiscount	
,NULL iLineDiscountReasonID	,NULL iReturnReasonID	,0 fTaxRate	,0 bIsSerialItem	,1 bIsWhseItem	,0 fAddCost	,NULL cTradeinItem	

,SalesStockId iStockCodeID	,0 iJobID	,DelMarketId iWarehouseID	
,TaxTypeId iTaxTypeID	,1 iPriceListNameID	
,SalesAmntIncl fQuantityLineTotIncl	,SalesAmntExcl fQuantityLineTotExcl	
,GrossSalesAmntIncl fQuantityLineTotInclNoDisc	
,GrossSalesAmntExcl fQuantityLineTotExclNoDisc	,TaxAmnt fQuantityLineTaxAmount	,TaxAmnt fQuantityLineTaxAmountNoDisc	,SalesAmntIncl fQtyChangeLineTotIncl	
,SalesAmntExcl fQtyChangeLineTotExcl	
,GrossSalesAmntIncl fQtyChangeLineTotInclNoDisc	,GrossSalesAmntExcl fQtyChangeLineTotExclNoDisc	
,TaxAmnt fQtyChangeLineTaxAmount	,TaxAmnt fQtyChangeLineTaxAmountNoDisc	,SalesAmntIncl fQtyToProcessLineTotIncl	,SalesAmntExcl fQtyToProcessLineTotExcl	
,SalesAmntIncl fQtyToProcessLineTotInclNoDisc	,SalesAmntExcl fQtyToProcessLineTotExclNoDisc	,TaxAmnt fQtyToProcessLineTaxAmount	
,TaxAmnt fQtyToProcessLineTaxAmountNoDisc	,0 fQtyLastProcessLineTotIncl	,0 fQtyLastProcessLineTotExcl	,0 fQtyLastProcessLineTotInclNoDisc	
,0 fQtyLastProcessLineTotExclNoDisc	,0 fQtyLastProcessLineTaxAmount	,0 fQtyLastProcessLineTaxAmountNoDisc	,0 fQtyProcessedLineTotIncl	
,0 fQtyProcessedLineTotExcl	,0 fQtyProcessedLineTotInclNoDisc	,0 fQtyProcessedLineTotExclNoDisc	,0 fQtyProcessedLineTaxAmount	
,0 fQtyProcessedLineTaxAmountNoDisc	,0 fUnitPriceExclForeign	,0 fUnitPriceInclForeign	,NULL fUnitCostForeign	,0 fAddCostForeign	
,0 fQuantityLineTotInclForeign	,0 fQuantityLineTotExclForeign	,0 fQuantityLineTotInclNoDiscForeign	,0 fQuantityLineTotExclNoDiscForeign	
,0 fQuantityLineTaxAmountForeign	,0 fQuantityLineTaxAmountNoDiscForeign	,0 fQtyChangeLineTotInclForeign	,0 fQtyChangeLineTotExclForeign	
,0 fQtyChangeLineTotInclNoDiscForeign	,0 fQtyChangeLineTotExclNoDiscForeign	,0 fQtyChangeLineTaxAmountForeign	
,0 fQtyChangeLineTaxAmountNoDiscForeign	,0 fQtyToProcessLineTotInclForeign	,0 fQtyToProcessLineTotExclForeign	,0 fQtyToProcessLineTotInclNoDiscForeign	
,0 fQtyToProcessLineTotExclNoDiscForeign	,0 fQtyToProcessLineTaxAmountForeign	,0 fQtyToProcessLineTaxAmountNoDiscForeign	
,0 fQtyLastProcessLineTotInclForeign	,0 fQtyLastProcessLineTotExclForeign	,0 fQtyLastProcessLineTotInclNoDiscForeign	
,0 fQtyLastProcessLineTotExclNoDiscForeign	,0 fQtyLastProcessLineTaxAmountForeign	,0 fQtyLastProcessLineTaxAmountNoDiscForeign	
,0 fQtyProcessedLineTotInclForeign	,0 fQtyProcessedLineTotExclForeign	,0 fQtyProcessedLineTotInclNoDiscForeign	,0 fQtyProcessedLineTotExclNoDiscForeign
,0 fQtyProcessedLineTaxAmountForeign	,0 fQtyProcessedLineTaxAmountNoDiscForeign	,0 iLineRepID	
,DelFarmId iLineProjectID	,0 iLedgerAccountID	,0 iModule	
,1 bChargeCom	,0 bIsLotItem	,0 iMFPID	
,RowNum iLineID	,0 iLinkedLineID	,NULL fQtyLinkedUsed	,NULL fUnitPriceInclOrig	,NULL fUnitPriceExclOrig	
,NULL fUnitPriceInclForeignOrig	,NULL fUnitPriceExclForeignOrig	,0 iDeliveryMethodID	,NULL fQtyDeliver	
,SalesDate dDeliveryDate	,0 iDeliveryStatus	,NULL fQtyForDelivery	,0 bPromotionApplied	,0 fPromotionPriceExcl	,0 fPromotionPriceIncl	
,'''' cPromotionCode	,0 iSOLinkedPOLineID	,0 fLength	,0 fWidth	,0 fHeight	,0 iPieces	,0 iPiecesToProcess	,0 iPiecesLastProcess	
,0 iPiecesProcessed	,0 iPiecesReserved	,0 iPiecesDeliver	,0 iPiecesForDelivery	
,SalesQty fQuantityUR	,SalesQty fQtyChangeUR	,SalesQty fQtyToProcessUR	,0 fQtyLastProcessUR	,0 fQtyProcessedUR	,0 fQtyReservedUR	
,0 fQtyReservedChangeUR	,NULL fQtyDeliverUR	,NULL fQtyForDeliveryUR	,NULL fQtyLinkedUsedUR	,NULL iPiecesLinkedUsed	,0 iSalesWhseID	
,0 _btblInvoiceLines_iBranchID	,NULL _btblInvoiceLines_dCreatedDate	,NULL _btblInvoiceLines_dModifiedDate	
,NULL _btblInvoiceLines_iCreatedBranchID	,NULL _btblInvoiceLines_iModifiedBranchID	,NULL _btblInvoiceLines_iCreatedAgentID	
,NULL _btblInvoiceLines_iModifiedAgentID	,NULL _btblInvoiceLines_iChangeSetID	,NULL _btblInvoiceLines_Checksum	,0 bReverseChargeApplied	
,NULL iMajorIndustryCodeID	,NULL iCancellationReasonID	,0 fRecommendedRetailPrice	,NULL ulIDInvTxSTActivity	,NULL ulIDInvTxSTCostCentre	
,NULL ubIDInvTxSTNonEligible	,NULL ufIDInvTxSTOdoHour	,NULL ulIDInvTxSTImplement	,NULL ufIDInvTxSTPumpEnd	,NULL ulIDInvTxSTPumpNo	
,NULL ufIDInvTxSTRate	,NULL ufIDInvTxSTPumpStart	,NULL ucIDInvTxSTImplementCode	,NULL ufIDInvTxSTImplementRate	,NULL ufIDInvTxSTKmHours	
,0 iSelectedBarcodeID
,InvoiceLineIndex uiIDSOrdTxSTInvLineId
--Select *
from 
(
	Select 
	ROW_NUMBER() OVER (Partition by InvoiceIndex ORDER BY InvoiceIndex ) RowNum
	,InvoiceLineIndex
	,DelNoteNo+''-''+InvoiceNo DelInv
	,InvoiceIndex	,InvoiceDate	,InvoiceNo	,InvoiceDelNoteId	,InvoiceiClientId	,DelNoteNo	,DelMarketId	
	,DelFarmId	,DelTransporter	,SalesDate	,DocketNumber	,SalesStockId	,ProductDescription	
	,GrossSalesAmnt GrossSalesAmntIncl,GrossSalesAmnt*(100/(100+TaxRate)) GrossSalesAmntExcl
	,DiscountAmnt
	--,(CASE WHEN GrossSalesAmnt not between -.001 and .001 THEN GrossSalesAmnt ELSE 1 END)
	,(DiscountAmnt/(CASE WHEN GrossSalesAmnt not between -.001 and .001 THEN GrossSalesAmnt ELSE 1 END))*100 DiscountPercent
	,SalesQty	
	,SalesAmnt SalesAmntIncl, GrossSalesAmnt/SalesQty PriceIncl	
	,SalesAmntExcl	,(GrossSalesAmnt*(100/(100+TaxRate)))/SalesQty PriceExcl
	,TaxAmnt	,Taxrate	,TaxTypeId
	--Select *
	from [mkt].[_uvMarketInvoiceLines]
	where SalesQty <> 0
	) LIN 
JOIN (Select AutoIndex,ExtOrderNum from [UB_UITDRAAI_BDY].dbo.InvNum)	NUM	on LIN.DelInv = NUM.ExtOrderNum 
--LEFT JOIN (Select iInvoiceId from [UB_UITDRAAI_BDY].dbo._btblInvoiceLines) LINES on LINES.iInvoiceId = NUM.AutoIndex
where NUM.AutoIndex  not in (Select Distinct iInvoiceId from [UB_UITDRAAI_BDY].dbo._btblInvoiceLines) 

----------------------------------------------------------------------------------------------
--7. Update [InvoiceHeader] with Evo SO Number

--Select InvoiceDelNoteNo,InvoiceNo,InvoiceDelNoteNo+''-''+InvoiceNo,ZZ.OrderNum,InvoiceEvoSONumber,InvDate
--	Select *
UPDATE HEA SET InvoiceEvoSONumber = OrderNum
from [mkt].[InvoiceHeader] HEA
OUTER APPLY (
		Select TOP 1 ExtOrderNum,DocState,OrderNum,InvDate--,* 
		from [UB_UITDRAAI_BDY].dbo.InvNum NUM
		where DocType = 4
		and NUM.ExtOrderNum = InvoiceEvoExtOrder
		ORDER BY AutoIndex DESC
		)ZZ 
where InvoiceEvoSONumber is NULL
or InvoiceEvoSONumber <> OrderNum


----------------------------------------------------------------------------------------------
--8. Update [InvoiceHeader] with Evo Invoice Number

--Select 
--	InvoiceDelNoteNo,InvoiceNo
--	,InvoiceDelNoteNo+''-''+InvoiceNo
--	,ZZ.InvNumber,InvoiceEvoInvNumber
----	Select *
UPDATE HEA SET InvoiceEvoInvNumber = InvNumber
from [mkt].[InvoiceHeader] HEA
JOIN (
		Select ExtOrderNum,DocState,OrderNum,InvNumber--,* 
		from [UB_UITDRAAI_BDY].dbo.InvNum NUM
		where Docstate = 4
		and DocType = 4
		--where ExtOrderNum like ''%32394159-2%''
		)ZZ on ZZ.ExtOrderNum = InvoiceEvoExtOrder and ZZ.OrderNum =  InvoiceEvoSONumber 

where InvoiceEvoInvNumber is NULL
or InvoiceEvoInvNumber <> InvNumber

----------------------------------------------------------------------------------------------
--9. Update [InvoiceHeader] with Evo SO Number where  SO no longer exist


UPDATE HEA SET InvoiceEvoSONumber = OrderNum
--Select InvoiceEvoSONumber,* 
from [mkt].[InvoiceHeader] HEA
LEFT JOIN (
		Select ExtOrderNum,DocState,OrderNum--,* 
		from [UB_UITDRAAI_BDY].dbo.InvNum NUM
		--where ExtOrderNum like ''%32394159-2%''
		)ZZ on ZZ.OrderNum = InvoiceEvoSONumber
where OrderNum is NULL

----------------------------------------------------------------------------------------------
--10. Update [_etblStockQtys] 
EXEC mkt.[SIGUpdateEvoSOQty]
----------------------------------------------------------------------------------------------
--11. Write Stock Costs on Invoice back to sales lines

EXEC mkt.SIGUpdateInvoiceCosts
----------------------------------------------------------------------------------------------
--12. Update Packaging Cost
EXEC [mkt].SIGUpdatePackagingCost
----------------------------------------------------------------------------------------------
--13. Update Fermesync with Updated Evo Info
EXEC [mkt].[SIGUpdateMarketFromEvoInvoices]
----------------------------------------------------------------------------------------------
--14. Remove Credit Notes Invoiced
EXEC [mkt].[SIGRemoveCreditNotedInvoice]
EXEC[mkt].[SIGUpdatePackagingCost]
EXEC [mkt].[SIGUpdateWeightTransport]
EXEC [mkt].[SIGUpdateDeliveryNoteLineTotals]

');

    -- mkt.SIGCreateTransportPO
    EXEC(N'CREATE OR ALTER PROCEDURE [mkt].[SIGCreateTransportPO] as
--------------------------------------------------------------------------------------------------------
--1. Find PO numbers deleted Header
EXEC [mkt].[SIGUpdateWeightTransport]
--------------------------------------------------------------------------------------------------------
--2. Find PO numbers deleted Header
Update HEA SET TransportEvoPONumber = NULL
--Select DelNoteNo,NUM.OrderNum,HEA.TransportEvoPONumber,* 
from [mkt].[DeliveryNoteHeader] HEA
LEFT JOIN (
			Select * from [UB_UITDRAAI_BDY].dbo.InvNum NUM 
			where NUM.DocType = 5 and NUM.DocFlag = 1
			)NUM on NUM.OrderNum = HEA.TransportEvoPONumber
JOIN _uvMarketTransporter TRN on TRN.TransporterAccount = HEA.DelTransporter
where TRN.TransporterType = ''External''
and TransportEvoPONumber is not NULL
and OrderNum is NULL
-------------------------------------------------------------------------------------------------------------
--3. CREATE InvNUM
INSERT INTO [UB_UITDRAAI_BDY].dbo.InvNum(DocType	,DocVersion	,DocState	,DocFlag	,OrigDocID	,InvNumber	,GrvNumber	,GrvID	,AccountID	,Description	,InvDate	,OrderDate	,DueDate	,DeliveryDate	,TaxInclusive	,Email_Sent	,Address1	,Address2	,Address3	,Address4	,Address5	,Address6	,PAddress1	,PAddress2	,PAddress3	,PAddress4	,PAddress5	,PAddress6	,DelMethodID	,DocRepID	,OrderNum	,DeliveryNote	,InvDisc	,InvDiscReasonID	,Message1	,Message2	,Message3	,ProjectID	,TillID	,POSAmntTendered	,POSChange	,GrvSplitFixedCost	,GrvSplitFixedAmnt	,OrderStatusID	,OrderPriorityID	,ExtOrderNum	,ForeignCurrencyID	,InvDiscAmnt	,InvDiscAmntEx	,InvTotExclDEx	,InvTotTaxDEx	,InvTotInclDEx	,InvTotExcl	,InvTotTax	,InvTotIncl	,OrdDiscAmnt	,OrdDiscAmntEx	,OrdTotExclDEx	,OrdTotTaxDEx	,OrdTotInclDEx	,OrdTotExcl	,OrdTotTax	,OrdTotIncl	,bUseFixedPrices	,iDocPrinted	,iINVNUMAgentID	,fExchangeRate	,fGrvSplitFixedAmntForeign	,fInvDiscAmntForeign	,fInvDiscAmntExForeign	,fInvTotExclDExForeign	,fInvTotTaxDExForeign	,fInvTotInclDExForeign	,fInvTotExclForeign	,fInvTotTaxForeign	,fInvTotInclForeign	,fOrdDiscAmntForeign	,fOrdDiscAmntExForeign	,fOrdTotExclDExForeign	,fOrdTotTaxDExForeign	,fOrdTotInclDExForeign	,fOrdTotExclForeign	,fOrdTotTaxForeign	,fOrdTotInclForeign	,cTaxNumber	,cAccountName	,iProspectID	,iOpportunityID	,InvTotRounding	,OrdTotRounding	,fInvTotForeignRounding	,fOrdTotForeignRounding	,bInvRounding	,iInvSettlementTermsID	,cSettlementTermInvMsg	,iOrderCancelReasonID	,iLinkedDocID	,bLinkedTemplate	,InvTotInclExRounding	,OrdTotInclExRounding	,fInvTotInclForeignExRounding	,fOrdTotInclForeignExRounding	,iEUNoTCID	,iPOAuthStatus	,iPOIncidentID	,iSupervisorID	,iMergedDocID	,iDocEmailed	,fDepositAmountForeign	,fRefundAmount	,bTaxPerLine	,fDepositAmountTotal	,fDepositAmountUnallocated	,fDepositAmountNew	,fDepositAmountTotalForeign	,fDepositAmountUnallocatedForeign	,fRefundAmountForeign	,KeepAsideCollectionDate	,KeepAsideExpiryDate	,cContact	,cTelephone	,cFax	,cEmail	,cCellular	,imgOrderSignature	,iInsuranceState	,cAuthorisedBy	,cClaimNumber	,cPolicyNumber	,dIncidentDate	,cExcessAccName	,cExcessAccCont1	,cExcessAccCont2	,fExcessAmt	,fExcessPct	,fExcessExclusive	,fExcessInclusive	,fExcessTax	,fAddChargeExclusive	,fAddChargeTax	,fAddChargeInclusive	,fAddChargeExclusiveForeign	,fAddChargeTaxForeign	,fAddChargeInclusiveForeign	,fOrdAddChargeExclusive	,fOrdAddChargeTax	,fOrdAddChargeInclusive	,fOrdAddChargeExclusiveForeign	,fOrdAddChargeTaxForeign	,fOrdAddChargeInclusiveForeign	,iInvoiceSplitDocID	,cGIVNumber	,bIsDCOrder	,iDCBranchID	,iSalesBranchID	,InvNum_iBranchID	,InvNum_dCreatedDate	,InvNum_dModifiedDate	,InvNum_iCreatedBranchID	,InvNum_iModifiedBranchID	,InvNum_iCreatedAgentID	,InvNum_iModifiedAgentID	,InvNum_iChangeSetID	,InvNum_Checksum	,iCancellationReasonID	,bIDFProccessed	,bSBSI	,iImportDeclarationID	,cPermitNumber	,iStateID	,cDPOrdServiceTaskNo	,cDSOrdServiceTaskNo	,cDCrnServiceTaskNo	,cDSMExtOrderNum	,cHash	,cRevenueIntegration
)

Select 
5 DocType	,2 DocVersion	,1 DocState	,1 DocFlag	,0 OrigDocID	,'''' InvNumber	,'''' GrvNumber	,0 GrvID	
,TransporterDCLink AccountID,PODescr Description,DelDate InvDate
,DelDate OrderDate	,DelDate DueDate	,DelDate DeliveryDate	,0 TaxInclusive	,1 Email_Sent	
,Physical1 Address1	,Physical2 Address2	,Physical3 Address3	,PhysicalPC Address4	,'''' Address5	,'''' Address6	
,Post1 PAddress1	,Post2 PAddress2	,Post3 PAddress3	,PostPC PAddress4	,'''' PAddress5	,'''' PAddress6	
,0 DelMethodID	,0 DocRepID	
,OrderPrefix+ RIGHT(''000000000000000''+CAST(NextCustNo-1+RowNum AS VARCHAR),CNoPadLgth ) OrderNum	
,'''' DeliveryNote	,0 InvDisc	,0 InvDiscReasonID	,'''' Message1	,'''' Message2	,'''' Message3	,0 ProjectID	,0 TillID	,0 POSAmntTendered	
,0 POSChange	,0 GrvSplitFixedCost	,0 GrvSplitFixedAmnt	,0 OrderStatusID	,4 OrderPriorityID	
,DelNoteNo ExtOrderNum	,0 ForeignCurrencyID	,0 InvDiscAmnt	,0 InvDiscAmntEx	
,DelTransportCostExcl InvTotExclDEx	,VAT InvTotTaxDEx	,DelTransportCostIncl InvTotInclDEx	
,DelTransportCostExcl InvTotExcl	,VAT InvTotTax	,DelTransportCostIncl InvTotIncl	,0 OrdDiscAmnt	,0 OrdDiscAmntEx	
,DelTransportCostExcl OrdTotExclDEx	,VAT OrdTotTaxDEx	,DelTransportCostIncl OrdTotInclDEx	
,DelTransportCostExcl OrdTotExcl	,VAT OrdTotTax	,DelTransportCostIncl OrdTotIncl	,0 bUseFixedPrices	,NULL iDocPrinted	
,9 iINVNUMAgentID	,0 fExchangeRate	,0 fGrvSplitFixedAmntForeign	,0 fInvDiscAmntForeign	,0 fInvDiscAmntExForeign	
,0 fInvTotExclDExForeign	,0 fInvTotTaxDExForeign	,0 fInvTotInclDExForeign	,0 fInvTotExclForeign	,0 fInvTotTaxForeign	
,0 fInvTotInclForeign	,0 fOrdDiscAmntForeign	,0 fOrdDiscAmntExForeign	,0 fOrdTotExclDExForeign	,0 fOrdTotTaxDExForeign	
,0 fOrdTotInclDExForeign	,0 fOrdTotExclForeign	,0 fOrdTotTaxForeign	,0 fOrdTotInclForeign	
,Tax_Number cTaxNumber	,VENName cAccountName	,0 iProspectID	,0 iOpportunityID	,0 InvTotRounding	,0 OrdTotRounding	
,0 fInvTotForeignRounding	,0 fOrdTotForeignRounding	,1 bInvRounding	,0 iInvSettlementTermsID	,NULL cSettlementTermInvMsg	
,0 iOrderCancelReasonID	,0 iLinkedDocID	,0 bLinkedTemplate	
,DelTransportCostIncl InvTotInclExRounding	,DelTransportCostIncl OrdTotInclExRounding	,0 fInvTotInclForeignExRounding	
,0 fOrdTotInclForeignExRounding	,0 iEUNoTCID	,0 iPOAuthStatus	,0 iPOIncidentID	,0 iSupervisorID	,0 iMergedDocID	,0 iDocEmailed	
,NULL fDepositAmountForeign	,NULL fRefundAmount	,1 bTaxPerLine	,0 fDepositAmountTotal	,0 fDepositAmountUnallocated	,0 fDepositAmountNew	
,NULL fDepositAmountTotalForeign	,NULL fDepositAmountUnallocatedForeign	,NULL fRefundAmountForeign	,NULL KeepAsideCollectionDate	
,NULL KeepAsideExpiryDate	
,Contact_Person cContact	,Telephone cTelephone	,'''' cFax	,EMail cEmail	,'''' cCellular	,NULL imgOrderSignature	,0 iInsuranceState	
,'''' cAuthorisedBy	,'''' cClaimNumber	,'''' cPolicyNumber	,NULL dIncidentDate	,'''' cExcessAccName	,'''' cExcessAccCont1	,'''' cExcessAccCont2	
,0 fExcessAmt	,0 fExcessPct	,0 fExcessExclusive	,0 fExcessInclusive	,0 fExcessTax	,0 fAddChargeExclusive	,0 fAddChargeTax	
,0 fAddChargeInclusive	,0 fAddChargeExclusiveForeign	,0 fAddChargeTaxForeign	,0 fAddChargeInclusiveForeign	,0 fOrdAddChargeExclusive	
,0 fOrdAddChargeTax	,0 fOrdAddChargeInclusive	,0 fOrdAddChargeExclusiveForeign	,0 fOrdAddChargeTaxForeign	,0 fOrdAddChargeInclusiveForeign	
,0 iInvoiceSplitDocID	,'''' cGIVNumber	,0 bIsDCOrder	,0 iDCBranchID	,0 iSalesBranchID	,0 InvNum_iBranchID	,NULL InvNum_dCreatedDate	
,NULL InvNum_dModifiedDate	,NULL InvNum_iCreatedBranchID	,NULL InvNum_iModifiedBranchID	,NULL InvNum_iCreatedAgentID	
,NULL InvNum_iModifiedAgentID	,NULL InvNum_iChangeSetID	,NULL InvNum_Checksum	,NULL iCancellationReasonID	,0 bIDFProccessed	,0 bSBSI	
,0 iImportDeclarationID	,'''' cPermitNumber	,0 iStateID	,NULL cDPOrdServiceTaskNo	,NULL cDSOrdServiceTaskNo	,NULL cDCrnServiceTaskNo	
,NULL cDSMExtOrderNum	,NULL cHash	,NULL cRevenueIntegration

--Select *
FROM
(
Select 
	ROW_NUMBER() OVER (ORDER BY DelIndex) RowNum
	,TransporterDCLink
	,REPLACE(PackhouseName,'' - Packhouse'','''')+'' to ''+DestinationCode PODescr
	,HEA.DelDate
	,Physical1	,Physical2	,Physical3	,Physical4	,Physical5	,PhysicalPC
	,Post1	,Post2	,Post3	,Post4	,Post5	,PostPC
	,OrderPrefix,NextCustNo,CNoPadLgth
	,HEA.DelNoteNo	
	,DelTransportCostExcl
	,DelTransportCostExcl*TaxRate/100 VAT
	,DelTransportCostExcl*(100+TaxRate)/100 DelTransportCostIncl
	,TaxRate,TTGrvID
	,VEN.Tax_Number ,VEN.Name	VENName		,VEN.Contact_Person,Telephone,VEN.EMail
--Select *
from [mkt].[DeliveryNoteHeader] HEA
JOIN [mkt].[_uvMarketTransporter] TRANS on TRANS.TransporterAccount = HEA.DelTransporter
JOIN  [mkt].[_uvDestination] DEST on DEST.idDestination = HEA.DelDestinationId
JOIN [mkt].[_uvPackhouses] PACKH on WhseLink = HEA.DelMarketId
JOIN [UB_UITDRAAI_BDY].dbo.Vendor VEN on VEN.DCLink = TRANS.TransporterDCLink
CROSS JOIN (
	Select 
	OrderPrefix,NextCustNo
	,CASE WHEN LEN(NextCustNo) > CNoPadLgth THEN LEN(NextCustNo) ELSE CNoPadLgth END as CNoPadLgth
	--,RIGHT(''000000000000000''+CAST(NextCustNo AS VARCHAR),CNoPadLgth )
	from [UB_UITDRAAI_BDY].dbo.OrdersDf
	where iModule = 1
	)ORD
CROSS JOIN (
		Select StockLink,stk.Code StockCode,DET.TTGrvID,TAX.TaxRate
		from [UB_UITDRAAI_BDY].dbo.StkItem STK 
		JOIN [UB_UITDRAAI_BDY].dbo._etblStockDetails DET on DET.StockID = STK.StockLink
		JOIN [UB_UITDRAAI_BDY].dbo.TaxRate TAX on TAX.idTaxRate = DET.TTGrvID
		where STK.Code like ''TRANSPORT''
		)STK
where HEA.DelTransportCostExcl >0 and TransporterType = ''External''
AND NOT EXISTS (
		Select ExtOrderNum ,NUM.AccountID
		from [UB_UITDRAAI_BDY].dbo.InvNum NUM
		where DocType = 5
		and NUM.ExtOrderNum = HEA.DelNoteNo
		and NUM.AccountID = TransporterDCLink
		)
--and DelNoteNo = ''22601''
and DelDate >= ''2026-05-01''
)DEL
---------------------------------------------------------------------------------------------------
--4. Update Next PO Number 
Update DF SET NextCustNo = NextOrderNo
--Select NextCustNo,NextOrderNo ,*
from [UB_UITDRAAI_BDY].dbo.OrdersDf DF
CROSS JOIN
(
	Select RIGHT(MAX(OrderNum),CNoPadLgth)+1 NextOrderNo --,MAX(OrderNum)
	from [UB_UITDRAAI_BDY].dbo.InvNum NUM
	CROSS JOIN (
		Select 
		OrderPrefix,NextCustNo
		,CASE WHEN LEN(NextCustNo) > CNoPadLgth THEN LEN(NextCustNo) ELSE CNoPadLgth END as CNoPadLgth 
		--,RIGHT(''000000000000000''+CAST(NextCustNo AS VARCHAR),CNoPadLgth )
		from [UB_UITDRAAI_BDY].dbo.OrdersDf
		where iModule = 1
		)ORD
	where DocType = 5
	and DocState in (1,2,4)
	and InvDate >= ''2024-08-07''
	GROUP BY CNoPadLgth
)ZZ
where iModule = 1


/*
Select * from [UB_UITDRAAI_BDY].dbo.InvNum
where Description = ''TEST Transport PO''
*/
-------------------------------------------------------------------------------------------------------------
--5. CREATE _btblInvoiceLines
INSERT INTO [UB_UITDRAAI_BDY].dbo._btblInvoiceLines(iInvoiceID	,iOrigLineID	,iGrvLineID	,iLineDocketMode	,cDescription	,iUnitsOfMeasureStockingID	,iUnitsOfMeasureCategoryID	,iUnitsOfMeasureID	,fQuantity	,fQtyChange	,fQtyToProcess	,fQtyLastProcess	,fQtyProcessed	,fQtyReserved	,fQtyReservedChange	,cLineNotes	,fUnitPriceExcl	,fUnitPriceIncl	,iUnitPriceOverrideReasonID	,fUnitCost	,fLineDiscount	,iLineDiscountReasonID	,iReturnReasonID	,fTaxRate	,bIsSerialItem	,bIsWhseItem	,fAddCost	,cTradeinItem	,iStockCodeID	,iJobID	,iWarehouseID	,iTaxTypeID	,iPriceListNameID	,fQuantityLineTotIncl	,fQuantityLineTotExcl	,fQuantityLineTotInclNoDisc	,fQuantityLineTotExclNoDisc	,fQuantityLineTaxAmount	,fQuantityLineTaxAmountNoDisc	,fQtyChangeLineTotIncl	,fQtyChangeLineTotExcl	,fQtyChangeLineTotInclNoDisc	,fQtyChangeLineTotExclNoDisc	,fQtyChangeLineTaxAmount	,fQtyChangeLineTaxAmountNoDisc	,fQtyToProcessLineTotIncl	,fQtyToProcessLineTotExcl	,fQtyToProcessLineTotInclNoDisc	,fQtyToProcessLineTotExclNoDisc	,fQtyToProcessLineTaxAmount	,fQtyToProcessLineTaxAmountNoDisc	,fQtyLastProcessLineTotIncl	,fQtyLastProcessLineTotExcl	,fQtyLastProcessLineTotInclNoDisc	,fQtyLastProcessLineTotExclNoDisc	,fQtyLastProcessLineTaxAmount	,fQtyLastProcessLineTaxAmountNoDisc	,fQtyProcessedLineTotIncl	,fQtyProcessedLineTotExcl	,fQtyProcessedLineTotInclNoDisc	,fQtyProcessedLineTotExclNoDisc	,fQtyProcessedLineTaxAmount	,fQtyProcessedLineTaxAmountNoDisc	,fUnitPriceExclForeign	,fUnitPriceInclForeign	,fUnitCostForeign	,fAddCostForeign	,fQuantityLineTotInclForeign	,fQuantityLineTotExclForeign	,fQuantityLineTotInclNoDiscForeign	,fQuantityLineTotExclNoDiscForeign	,fQuantityLineTaxAmountForeign	,fQuantityLineTaxAmountNoDiscForeign	,fQtyChangeLineTotInclForeign	,fQtyChangeLineTotExclForeign	,fQtyChangeLineTotInclNoDiscForeign	,fQtyChangeLineTotExclNoDiscForeign	,fQtyChangeLineTaxAmountForeign	,fQtyChangeLineTaxAmountNoDiscForeign	,fQtyToProcessLineTotInclForeign	,fQtyToProcessLineTotExclForeign	,fQtyToProcessLineTotInclNoDiscForeign	,fQtyToProcessLineTotExclNoDiscForeign	,fQtyToProcessLineTaxAmountForeign	,fQtyToProcessLineTaxAmountNoDiscForeign	,fQtyLastProcessLineTotInclForeign	,fQtyLastProcessLineTotExclForeign	,fQtyLastProcessLineTotInclNoDiscForeign	,fQtyLastProcessLineTotExclNoDiscForeign	,fQtyLastProcessLineTaxAmountForeign	,fQtyLastProcessLineTaxAmountNoDiscForeign	,fQtyProcessedLineTotInclForeign	,fQtyProcessedLineTotExclForeign	,fQtyProcessedLineTotInclNoDiscForeign	,fQtyProcessedLineTotExclNoDiscForeign	,fQtyProcessedLineTaxAmountForeign	,fQtyProcessedLineTaxAmountNoDiscForeign	,iLineRepID	,iLineProjectID	,iLedgerAccountID	,iModule	,bChargeCom	,bIsLotItem	,iMFPID	,iLineID	,iLinkedLineID	,fQtyLinkedUsed	,fUnitPriceInclOrig	,fUnitPriceExclOrig	,fUnitPriceInclForeignOrig	,fUnitPriceExclForeignOrig	,iDeliveryMethodID	,fQtyDeliver	,dDeliveryDate	,iDeliveryStatus	,fQtyForDelivery	,bPromotionApplied	,fPromotionPriceExcl	,fPromotionPriceIncl	,cPromotionCode	,iSOLinkedPOLineID	,fLength	,fWidth	,fHeight	,iPieces	,iPiecesToProcess	,iPiecesLastProcess	,iPiecesProcessed	,iPiecesReserved	,iPiecesDeliver	,iPiecesForDelivery	,fQuantityUR	,fQtyChangeUR	,fQtyToProcessUR	,fQtyLastProcessUR	,fQtyProcessedUR	,fQtyReservedUR	,fQtyReservedChangeUR	,fQtyDeliverUR	,fQtyForDeliveryUR	,fQtyLinkedUsedUR	,iPiecesLinkedUsed	,iSalesWhseID	,_btblInvoiceLines_iBranchID	,_btblInvoiceLines_dCreatedDate	,_btblInvoiceLines_dModifiedDate	,_btblInvoiceLines_iCreatedBranchID	,_btblInvoiceLines_iModifiedBranchID	,_btblInvoiceLines_iCreatedAgentID	,_btblInvoiceLines_iModifiedAgentID	,_btblInvoiceLines_iChangeSetID	,_btblInvoiceLines_Checksum	,iMajorIndustryCodeID	,iCancellationReasonID	,bReverseChargeApplied	,fRecommendedRetailPrice	,ufIDSOrdTxSTAgentPrice	,ufIDInvTxSTOdoHour	,ulIDInvTxSTCostCentre	,ulIDInvTxSTActivity	,ucIDSOrdTxSTMFP	,ucIDPOrdTxSTVragbrief	,ulIDInvTxSTImplement	,iSelectedBarcodeID	,ubIDInvTxSTNonEligible	,ulIDInvTxSTPumpNo	,ufIDInvTxSTPumpStart	,ufIDInvTxSTPumpEnd	,ufIDInvTxSTRate	,ucIDInvTxSTImpCode	,ufIDInvTxSTKmHours	,ucIDInvTxSTImplementCode	,ufIDInvTxSTImplementRate	,uiIDSOrdTxSTInvLineId
)
SELECT
AutoIndex iInvoiceID
,0 iOrigLineID	,0 iGrvLineID	,NULL iLineDocketMode	
,PODescr cDescription
,0 iUnitsOfMeasureStockingID	,0 iUnitsOfMeasureCategoryID	,0 iUnitsOfMeasureID	,1 fQuantity	,0 fQtyChange	,1 fQtyToProcess	
,0 fQtyLastProcess	,0 fQtyProcessed	,0 fQtyReserved	,0 fQtyReservedChange	,'''' cLineNotes	

,AmountExcl fUnitPriceExcl	,AmountIncl fUnitPriceIncl	,NULL iUnitPriceOverrideReasonID	,0 fUnitCost	,0 fLineDiscount	
,NULL iLineDiscountReasonID	,NULL iReturnReasonID	,TaxRate fTaxRate	,0 bIsSerialItem	,0 bIsWhseItem	,0 fAddCost	,NULL cTradeinItem	
,StockLink iStockCodeID	,0 iJobID	,0 iWarehouseID	,TTGrvID iTaxTypeID	,0 iPriceListNameID	,AmountIncl fQuantityLineTotIncl	,AmountExcl fQuantityLineTotExcl	
,AmountIncl fQuantityLineTotInclNoDisc	,AmountExcl fQuantityLineTotExclNoDisc	,VATAmnt fQuantityLineTaxAmount	,VATAmnt fQuantityLineTaxAmountNoDisc	
,0 fQtyChangeLineTotIncl	,0 fQtyChangeLineTotExcl	,0 fQtyChangeLineTotInclNoDisc	,0 fQtyChangeLineTotExclNoDisc	,0 fQtyChangeLineTaxAmount	
,0 fQtyChangeLineTaxAmountNoDisc	,AmountIncl fQtyToProcessLineTotIncl	,AmountExcl fQtyToProcessLineTotExcl	,AmountIncl fQtyToProcessLineTotInclNoDisc	
,AmountExcl fQtyToProcessLineTotExclNoDisc	,VATAmnt fQtyToProcessLineTaxAmount	,VATAmnt fQtyToProcessLineTaxAmountNoDisc	,0 fQtyLastProcessLineTotIncl	
,0 fQtyLastProcessLineTotExcl	,0 fQtyLastProcessLineTotInclNoDisc	,0 fQtyLastProcessLineTotExclNoDisc	,0 fQtyLastProcessLineTaxAmount	,0 fQtyLastProcessLineTaxAmountNoDisc	
,0 fQtyProcessedLineTotIncl	,0 fQtyProcessedLineTotExcl	,0 fQtyProcessedLineTotInclNoDisc	,0 fQtyProcessedLineTotExclNoDisc	
,0 fQtyProcessedLineTaxAmount	,0 fQtyProcessedLineTaxAmountNoDisc	,0 fUnitPriceExclForeign	,0 fUnitPriceInclForeign	,NULL fUnitCostForeign	
,0 fAddCostForeign	,0 fQuantityLineTotInclForeign	,0 fQuantityLineTotExclForeign	,0 fQuantityLineTotInclNoDiscForeign	,0 fQuantityLineTotExclNoDiscForeign	
,0 fQuantityLineTaxAmountForeign	,0 fQuantityLineTaxAmountNoDiscForeign	,0 fQtyChangeLineTotInclForeign	,0 fQtyChangeLineTotExclForeign	
,0 fQtyChangeLineTotInclNoDiscForeign	,0 fQtyChangeLineTotExclNoDiscForeign	,0 fQtyChangeLineTaxAmountForeign	,0 fQtyChangeLineTaxAmountNoDiscForeign	
,0 fQtyToProcessLineTotInclForeign	,0 fQtyToProcessLineTotExclForeign	,0 fQtyToProcessLineTotInclNoDiscForeign	,0 fQtyToProcessLineTotExclNoDiscForeign	
,0 fQtyToProcessLineTaxAmountForeign	,0 fQtyToProcessLineTaxAmountNoDiscForeign	,0 fQtyLastProcessLineTotInclForeign	,0 fQtyLastProcessLineTotExclForeign	
,0 fQtyLastProcessLineTotInclNoDiscForeign	,0 fQtyLastProcessLineTotExclNoDiscForeign	,0 fQtyLastProcessLineTaxAmountForeign	,0 fQtyLastProcessLineTaxAmountNoDiscForeign	
,0 fQtyProcessedLineTotInclForeign	,0 fQtyProcessedLineTotExclForeign	,0 fQtyProcessedLineTotInclNoDiscForeign	,0 fQtyProcessedLineTotExclNoDiscForeign	
,0 fQtyProcessedLineTaxAmountForeign	,0 fQtyProcessedLineTaxAmountNoDiscForeign	,0 iLineRepID	
,BSProjectId iLineProjectID	,0 iLedgerAccountID	
,0 iModule	,1 bChargeCom	,0 bIsLotItem	,0 iMFPID	
,LineNum iLineID	,0 iLinkedLineID	,NULL fQtyLinkedUsed	,NULL fUnitPriceInclOrig	,NULL fUnitPriceExclOrig	
,NULL fUnitPriceInclForeignOrig	,NULL fUnitPriceExclForeignOrig	,0 iDeliveryMethodID	,NULL fQtyDeliver	
,DelDate dDeliveryDate	,0 iDeliveryStatus	,NULL fQtyForDelivery	,0 bPromotionApplied	,0 fPromotionPriceExcl	,0 fPromotionPriceIncl	
,'''' cPromotionCode	,0 iSOLinkedPOLineID	,0 fLength	,0 fWidth	,0 fHeight	,0 iPieces	,0 iPiecesToProcess	,0 iPiecesLastProcess	
,0 iPiecesProcessed	,0 iPiecesReserved	,0 iPiecesDeliver	,0 iPiecesForDelivery	,1 fQuantityUR	,0 fQtyChangeUR	,1 fQtyToProcessUR	
,0 fQtyLastProcessUR	,0 fQtyProcessedUR	,0 fQtyReservedUR	,0 fQtyReservedChangeUR	,NULL fQtyDeliverUR	,NULL fQtyForDeliveryUR	,NULL fQtyLinkedUsedUR	
,NULL iPiecesLinkedUsed	,0 iSalesWhseID	,0 _btblInvoiceLines_iBranchID	,NULL _btblInvoiceLines_dCreatedDate	,NULL _btblInvoiceLines_dModifiedDate	
,NULL _btblInvoiceLines_iCreatedBranchID	,NULL _btblInvoiceLines_iModifiedBranchID	,NULL _btblInvoiceLines_iCreatedAgentID	
,NULL _btblInvoiceLines_iModifiedAgentID	,NULL _btblInvoiceLines_iChangeSetID	,NULL _btblInvoiceLines_Checksum	
,NULL iMajorIndustryCodeID	,NULL iCancellationReasonID	,0 bReverseChargeApplied	,0 fRecommendedRetailPrice	,NULL ufIDSOrdTxSTAgentPrice	
,NULL ufIDInvTxSTOdoHour	,NULL ulIDInvTxSTCostCentre	,NULL ulIDInvTxSTActivity	,NULL ucIDSOrdTxSTMFP	
,DelNoteNo ucIDPOrdTxSTVragbrief	,NULL ulIDInvTxSTImplement	,0 iSelectedBarcodeID	,NULL ubIDInvTxSTNonEligible	,NULL ulIDInvTxSTPumpNo	
,NULL ufIDInvTxSTPumpStart	,NULL ufIDInvTxSTPumpEnd	,NULL ufIDInvTxSTRate	,NULL ucIDInvTxSTImpCode	,NULL ufIDInvTxSTKmHours	
,NULL ucIDInvTxSTImplementCode	,NULL ufIDInvTxSTImplementRate	,NULL uiIDSOrdTxSTInvLineId

/*
Select * 
from [UB_UITDRAAI_BDY].dbo._btblInvoiceLines
where iInvoiceID = 127767
*/
FROM
(
Select 
	HEA.DelIndex,HEA.DelNoteNo,
         COALESCE( QTYFRM.BSProjectId, 0) BSProjectId
	,HEA.DelDate
	,ROW_NUMBER() OVER (PARTITION BY NUM.AutoIndex  ORDER BY BSProjectId) LineNum
	,REPLACE(PackhouseName,'' - Packhouse'','''')+'' to ''+DestinationCode PODescr
	,TTGrvID,TaxRate,StockLink
	--,ISNULL(DelTransportCostExcl,0) DelTransportCostExcl
	--,WeightDelivered/TotalWeightDelivered Percentage
	,ROUND(ISNULL(DelTransportCostExcl,0)*WeightDelivered/TotalWeightDelivered,2) AmountExcl
	,ROUND(ISNULL(DelTransportCostExcl,0)*WeightDelivered/TotalWeightDelivered*TaxRate/100,2) VATAmnt
	,ROUND(ISNULL(DelTransportCostExcl,0)*WeightDelivered/TotalWeightDelivered*(100+TaxRate)/100,2) AmountIncl
	,NUM.AutoIndex
	--,*
--Select QTYFRM.*
from [mkt].[DeliveryNoteHeader] HEA
JOIN [mkt].[_uvDestination] DEST on DEST.idDestination = HEA.DelDestinationId
JOIN [mkt].[_uvPackhouses]  PACKH on WhseLink = HEA.DelMarketId
JOIN [mkt].[_uvMarketTransporter] TRANS on TRANS.TransporterAccount = HEA.DelTransporter

JOIN (		
	Select 
		AutoIndex,ExtOrderNum ,NUM.AccountID
	from [UB_UITDRAAI_BDY].dbo.InvNum NUM
	where DocType = 5
	--and DocState = 1
	) NUM on NUM.ExtOrderNum = HEA.DelNoteNo and NUM.AccountID = TransporterDCLink
JOIN  mkt._uvDelQuantitiesHeader QTYHEA on QTYHEA.DelHeaderId = HEA.DelIndex
JOIN (
		Select DelHeaderId,TotalWeightDelivered WeightDelivered,BSProjectId 
		--Select *
		from  mkt._uvDelQuantitiesPerFarm
		--where DelHeaderId = 128
		)QTYFRM on QTYFRM.DelHeaderId = HEA.DelIndex
CROSS JOIN (
		Select StockLink,stk.Code StockCode,DET.TTGrvID,TAX.TaxRate
		from [UB_UITDRAAI_BDY].dbo.StkItem STK 
		JOIN [UB_UITDRAAI_BDY].dbo._etblStockDetails DET on DET.StockID = STK.StockLink
		JOIN [UB_UITDRAAI_BDY].dbo.TaxRate TAX on TAX.idTaxRate = DET.TTGrvID
		where STK.Code like ''TRANSPORT''
		)STK

where DelTransportCostExcl >0  and TransporterType = ''External''
and NOT EXISTS (
			Select 1
			from [UB_UITDRAAI_BDY].dbo._btblInvoiceLines LIN
			where LIN.iInvoiceID = NUM.AutoIndex
			)
--and WeightDelivered<>TotalWeightDelivered
--ORDER BY HEA.DelIndex
)ZZ
--------------------------------------------------------------------------------------------------------
--6. Update PO Number in Evo Back TO FermeSync
UPDATE HEA SET TransportEvoPONumber = OrderNum
--Select TransportEvoPONumber,OrderNum,ExtOrderNum,* 
from [mkt].[DeliveryNoteHeader] HEA
JOIN 
	(
	Select * 
	from [UB_UITDRAAI_BDY].dbo.InvNum NUM
	JOIN (	
			Select DCLink,Account ,iClassID 
			from [UB_UITDRAAI_BDY].dbo.Vendor 
			where iClassID = 1
	
			) VEN on VEN.DCLink = NUM.AccountID
		where Doctype = 5
		and Docstate = 1
	)NUM on NUM.ExtOrderNum = HEA.DelNoteNo
where TransportEvoPONumber is NULL

--------------------------------------------------------------------------------------------------------
--7. Update change of Supplier in Fermesync to InvNum on Unprocessed PO''s
UPDATE NUM SET AccountID = HEA.TransporterDCLink
--Select NUM.OrderNum,VEN.Account,DelTransporter,NUM.AccountID,HEA.TransporterDCLink--,*  
from [UB_UITDRAAI_BDY].dbo.InvNum NUM
JOIN [UB_UITDRAAI_BDY].dbo.Vendor VEN on VEN.DCLink = NUM.AccountID
JOIN (
		Select 
			TransportEvoPONumber,TRN.TransporterDCLink,DelTransporter--,
			--Select * 
		from [mkt].[DeliveryNoteHeader] HEA
		JOIN mkt._uvMarketTransporter TRN on TRN.TransporterAccount = HEA.DelTransporter
		where TRN.TransporterType = ''External''
		and TransportEvoPONumber is not NULL
		) HEA on HEA.TransportEvoPONumber = NUM.OrderNum
where Doctype = 5
and DocFlag = 1
and DocState = 1
and AccountID <> TransporterDCLink
--where OrderNum = ''UIT-PO22719''

--Select * 
----Update HEA SET DelTransporter = ''CRA001''
--from [mkt].[DeliveryNoteHeader] HEA
--where  TransportEvoPONumber = ''UIT-PO22719''
--------------------------------------------------------------------------------------------------------
--8. Update change of Delivery Note number in Fermesync to InvNum
UPDATE NUM SET ExtOrderNum = HEA.DelNoteNo
--Select NUM.OrderNum,NUM.ExtOrderNum,HEA.DelNoteNo--,*  
from [UB_UITDRAAI_BDY].dbo.InvNum NUM
JOIN [UB_UITDRAAI_BDY].dbo.Vendor VEN on VEN.DCLink = NUM.AccountID
JOIN (
		Select 
			TransportEvoPONumber,HEA.DelNoteNo--,* 
		from [mkt].[DeliveryNoteHeader] HEA
		JOIN mkt._uvMarketTransporter TRN on TRN.TransporterAccount = HEA.DelTransporter
		where TRN.TransporterType = ''External''
		and TransportEvoPONumber is not NULL
		) HEA on HEA.TransportEvoPONumber = NUM.OrderNum
where Doctype = 5
and DocFlag = 1
and DocState = 1
and ExtOrderNum<>HEA.DelNoteNo

--------------------------------------------------------------------------------------------------------
--9. Update change of Market Agent/Destination number in Fermesync to InvNum--Change Description field in InvNum

UPDATE NUM SET Description = LEFT(PackhouseName+'' to ''+AgentDestination ,40)
--Select NUM.OrderNum,NUM.Description,LEFT(PackhouseName+'' to ''+AgentDestination ,40) NewDescription,HEA.DelNoteNo,PackhouseName,AgentDestination--,*  
from [UB_UITDRAAI_BDY].dbo.InvNum NUM
JOIN [UB_UITDRAAI_BDY].dbo.Vendor VEN on VEN.DCLink = NUM.AccountID
JOIN (
		Select 
			TransportEvoPONumber,HEA.DelNoteNo,PH.PackhouseName,AGENT.AgentDestination
			--Select * 
		from [mkt].[DeliveryNoteHeader] HEA
		JOIN mkt._uvMarketTransporter TRN on TRN.TransporterAccount = HEA.DelTransporter
		JOIN mkt._uvPackhouses PH on PH.WhseLink = HEA.DelMarketId
		JOIN mkt._uvMarketAgent AGENT on AGENT.DCLink = HEA.DeliClientId
		where TRN.TransporterType = ''External''
		and TransportEvoPONumber is not NULL
		) HEA on HEA.TransportEvoPONumber = NUM.OrderNum
where Doctype = 5
and DocFlag = 1
and DocState = 1
and NUM.Description <>LEFT(PackhouseName+'' to ''+AgentDestination ,40)
--------------------------------------------------------------------------------------------------------
--10. Update change of Market Agent/Destination number in Fermesync to InvNum--Change Description field in _btblInvoiceLines

UPDATE LIN SET cDescription = LEFT(PackhouseName+'' to ''+AgentDestination ,40)
--Select NUM.OrderNum,NUM.Description,LIN.cDescription,LEFT(PackhouseName+'' to ''+AgentDestination ,40) NewDescription,HEA.DelNoteNo,PackhouseName,AgentDestination--,*  
from [UB_UITDRAAI_BDY].dbo._btblInvoiceLines LIN
JOIN [UB_UITDRAAI_BDY].dbo.InvNum NUM on NUM.AutoIndex = LIN.iInvoiceID
JOIN [UB_UITDRAAI_BDY].dbo.Vendor VEN on VEN.DCLink = NUM.AccountID
JOIN (
		Select 
			TransportEvoPONumber,HEA.DelNoteNo,PH.PackhouseName,AGENT.AgentDestination
			--Select * 
		from [mkt].[DeliveryNoteHeader] HEA
		JOIN mkt._uvMarketTransporter TRN on TRN.TransporterAccount = HEA.DelTransporter
		JOIN mkt._uvPackhouses PH on PH.WhseLink = HEA.DelMarketId
		JOIN mkt._uvMarketAgent AGENT on AGENT.DCLink = HEA.DeliClientId
		where TRN.TransporterType = ''External''
		and TransportEvoPONumber is not NULL
		) HEA on HEA.TransportEvoPONumber = NUM.OrderNum
where Doctype = 5
and DocFlag = 1
and DocState = 1
and LIN.cDescription <>LEFT(PackhouseName+'' to ''+AgentDestination ,40)

--------------------------------------------------------------------------------------------------------
--11. Change of Amounts: Update unprocessed PO Headers in Evo Back with Updated Values in Fermesync 

--Select 
--	ExtOrderNum,Description,DelNoteNo
--	,InvTotExclDEx	,InvTotExcl	,OrdTotExclDEx	,OrdTotExcl	,DelTransportCostExcl	
--	,InvTotTaxDEx	,InvTotTax	,OrdTotTaxDEx	,OrdTotTax	,TaxAmnt	
--	,InvTotInclDEx	,InvTotIncl	,OrdTotInclDEx	,OrdTotIncl	,InvTotInclExRounding	,OrdTotInclExRounding	,DelTransportCostIncl
--	,* 
UPDATE NUM SET InvTotExclDEx = DelTransportCostExcl	,InvTotExcl = DelTransportCostExcl	,OrdTotExclDEx = DelTransportCostExcl	,OrdTotExcl = DelTransportCostExcl,InvTotTaxDEx = TaxAmnt	,InvTotTax = TaxAmnt	,OrdTotTaxDEx = TaxAmnt	,OrdTotTax = TaxAmnt,InvTotInclDEx = DelTransportCostIncl	,InvTotIncl = DelTransportCostIncl	,OrdTotInclDEx = DelTransportCostIncl	,OrdTotIncl = DelTransportCostIncl	,InvTotInclExRounding = DelTransportCostIncl	,OrdTotInclExRounding = DelTransportCostIncl
from [UB_UITDRAAI_BDY].dbo.InvNum NUM
JOIN
(
Select 
	ROW_NUMBER() OVER (ORDER BY DelNoteNo) RowNum
	,DelDate	,DelNoteNo,TransporterDCLink,DelTransporter,DelFarmId,ProdUnitCode
	,NUM.AutoIndex,NUM.OrderNum,idInvoiceLines
	,StockLink,StockCode,Description_1
	,TTGrvID,TaxRate
	,DelTransportCostExcl
	,DelTransportCostExcl*TaxRate/100 TaxAmnt
	,DelTransportCostExcl*(100+TaxRate)/100 DelTransportCostIncl
	,TransportEvoPONumber
--Select *
from [mkt].[DeliveryNoteHeader] HEA
CROSS JOIN (
			Select STK.StockLink,STK.Code StockCode,STK.Description_1,TTGrvID,TAX.TaxRate from [UB_UITDRAAI_BDY].dbo.StkItem STK
			JOIN (
					Select StockId,TTGrvId from [UB_UITDRAAI_BDY].dbo._etblStockDetails where WhseId <1
					)DET on DET.StockId = STK.StockLink
			JOIN [UB_UITDRAAI_BDY].dbo.TaxRate TAX on TAX.idTaxRate = TTGrvID
			 where STK.Code like ''TRANSPORT''
			)STK
 JOIN (
		Select 
			TransporterDCLink	,TransporterAccount
		--Select *
		from [mkt].[_uvMarketTransporter] 
		where TransporterType = ''External''
			)TRNS ON TRNS.TransporterAccount = DelTransporter
JOIN [mkt].[_uvMarketProdUnit] PROJ on PROJ.ProjectLink = DelFarmId
LEFT JOIN [UB_UITDRAAI_BDY].dbo.InvNUM NUM on NUM.AccountID = TRNS.TransporterDCLink and NUM.ExtOrderNum = HEA.DelNoteNo
LEFT JOIN [UB_UITDRAAI_BDY].dbo._btblInvoiceLines LIN on LIN.iInvoiceID = NUM.AutoIndex
where DelTransportCostExcl is not NULL And Doctype = 5 and Docstate = 1
--and LIN.iInvoiceID is NULL
) DEL on DEL.TransportEvoPONumber = NUM.OrderNum and DEL.TransporterDCLink = NUM.AccountID
where  InvTotExcl <> DelTransportCostExcl
and NUM.DocState = 1
--------------------------------------------------------------------------------------------------------
--12. Update unprocessed PO Lines in Evo Back with Updated Values in Fermesync

--Select fQuantityLineTaxAmount ,TaxAmnt,fUnitPriceExcl , DelTransportCostExcl,fUnitPriceIncl , DelTransportCostIncl


--LIN.*
UPDATE LIN SET fQuantityLineTaxAmount = TaxAmnt	,fQuantityLineTaxAmountNoDisc = TaxAmnt	,fQtyChangeLineTaxAmount = TaxAmnt	,fQtyChangeLineTaxAmountNoDisc = TaxAmnt	,fQtyToProcessLineTaxAmount = TaxAmnt	,fQtyToProcessLineTaxAmountNoDisc = TaxAmnt,fUnitPriceExcl = DelTransportCostExcl	,fQuantityLineTotExcl = DelTransportCostExcl	,fQuantityLineTotExclNoDisc = DelTransportCostExcl	,fQtyChangeLineTotExcl = DelTransportCostExcl	,fQtyChangeLineTotExclNoDisc = DelTransportCostExcl	,fQtyToProcessLineTotExcl = DelTransportCostExcl	,fQtyToProcessLineTotExclNoDisc = DelTransportCostExcl,fUnitPriceIncl = DelTransportCostIncl	,fQuantityLineTotIncl = DelTransportCostIncl	,fQuantityLineTotInclNoDisc = DelTransportCostIncl	,fQtyChangeLineTotIncl = DelTransportCostIncl	,fQtyChangeLineTotInclNoDisc = DelTransportCostIncl	,fQtyToProcessLineTotIncl = DelTransportCostIncl	,fQtyToProcessLineTotInclNoDisc = DelTransportCostIncl
--Select *
from [UB_UITDRAAI_BDY].dbo._btblInvoiceLines LIN
JOIN
(
Select 
	ROW_NUMBER() OVER (ORDER BY DelNoteNo) RowNum
	,DelDate	,DelNoteNo,TransporterDCLink,DelTransporter,BSProjectId DelFarmId,ProdUnitCode
	,NUM.AutoIndex,NUM.OrderNum,idInvoiceLines
	,StockLink,StockCode,Description_1,PCK.PackhouseName,AGENT.AgentDestination
	,TTGrvID,TaxRate
	,DelTransportCostExcl
	,DelTransportCostExcl*TaxRate/100 TaxAmnt
	,DelTransportCostExcl*(100+TaxRate)/100 DelTransportCostIncl
	,NUM.OrdTotExcl
--Select *
from [mkt].[DeliveryNoteHeader] HEA
JOIN (Select DelHeaderId,TotalWeightDelivered from  _uvDelQuantitiesHeader)QTYHEA on QTYHEA.DelHeaderId = HEA.DelIndex
JOIN (
		Select DelHeaderId,TotalWeightDelivered WeightDelivered,BSProjectId 
		from  mkt._uvDelQuantitiesPerFarm
		--where DelHeaderId = 128
		)QTYFRM on QTYHEA.DelHeaderId = HEA.DelIndex

JOIN [mkt].[_uvPackhouses] PCK on PCK.WhseLink = HEA.DelMarketId
JOIN [mkt].[_uvMarketAgent] AGENT on AGENT.DCLink = HEA.DeliClientId

CROSS JOIN (
			Select STK.StockLink,STK.Code StockCode,STK.Description_1,TTGrvID,TAX.TaxRate from [UB_UITDRAAI_BDY].dbo.StkItem STK
			JOIN (
					Select StockId,TTGrvId from [UB_UITDRAAI_BDY].dbo._etblStockDetails where WhseId <1
					)DET on DET.StockId = STK.StockLink
			JOIN [UB_UITDRAAI_BDY].dbo.TaxRate TAX on TAX.idTaxRate = TTGrvID
			 where STK.Code like ''TRANSPORT''
			)STK
 JOIN (
		Select 
			TransporterDCLink	,TransporterAccount
		--Select *
		from [mkt].[_uvMarketTransporter] 
		where TransporterType = ''External''
			)TRNS ON TRNS.TransporterAccount = DelTransporter
JOIN [mkt].[_uvMarketProdUnit] PROJ on PROJ.ProjectLink = DelFarmId
JOIN [UB_UITDRAAI_BDY].dbo.InvNUM NUM 
on NUM.AccountID = TRNS.TransporterDCLink 
and NUM.ExtOrderNum = HEA.DelNoteNo 
and NUM.Doctype = 5 
and NUM.Docstate = 1
LEFT JOIN [UB_UITDRAAI_BDY].dbo._btblInvoiceLines LIN on LIN.iInvoiceID = NUM.AutoIndex
where DelTransportCostExcl is not NULL
) DEL on LIN.iInvoiceID = DEL.AutoIndex and LIN.iLineProjectID = DEL.DelFarmId
where fQuantityLineTotExcl <> OrdTotExcl 





--------------------------------------------------------------------------------------------------------
--13. Update Fermesync with changed values

--Select DelNoteNo, DelTransportCostExcl, InvTotExcl, * 
UPDATE HEA SET DelTransportCostExcl = InvTotExcl
from [mkt].[DeliveryNoteHeader] HEA
JOIN [UB_UITDRAAI_BDY].dbo.InvNUM NUM on NUM.OrderNum = HEA.TransportEvoPONumber 
JOIN [UB_UITDRAAI_BDY].dbo.Vendor VEN ON VEN.DCLink = NUM.AccountID 
AND VEN.Account = HEA.DelTransporter
WHERE DocState = 4
AND DocFlag = 2
AND DelTransportCostExcl <> InvTotExcl
');

    -- mkt.SIGGetDashboardSummary
    EXEC(N'

CREATE OR ALTER PROCEDURE [mkt].[SIGGetDashboardSummary]
AS
BEGIN
    SET NOCOUNT ON;

    DECLARE @Today DATE = CAST(GETDATE() AS DATE);
    DECLARE @StartOfWeek DATE = DATEADD(DAY, -(DATEPART(WEEKDAY, GETDATE()) + @@DATEFIRST - 2) % 7, @Today);
    DECLARE @StartOfMonth DATE = DATEFROMPARTS(YEAR(@Today), MONTH(@Today), 1);

    -- Deliveries this month
    DECLARE @MonthDeliveries INT;
    SELECT @MonthDeliveries = COUNT(DelIndex)
    FROM DeliveryNoteHeader WITH (NOLOCK)
    WHERE DelDate >= @StartOfMonth;

    -- Total quantities
    DECLARE @TotalQtyDelivered INT, @TotalQtySold INT, @TotalQtyInvoiced INT;


	Select @TotalQtyDelivered = SUM(DelLineQuantityBags) 
	from DeliveryNoteLines

	Select 
	@TotalQtySold = SUM(DelLineTotalTotalQtySold), 
	@TotalQtyInvoiced = SUM(DelLineTotalTotalQtySoldInv) 
	from DeliveryNoteLineTotals

    -- Sales this week
    DECLARE @SoldThisWeek INT;
    SELECT @SoldThisWeek = ISNULL(SUM(SalesQty), 0)
    FROM SalesLines WITH (NOLOCK)
    WHERE SalesDate >= @StartOfWeek;

    -- Return all in one row
    SELECT 
        @MonthDeliveries AS MonthDeliveries,
        (@TotalQtyDelivered - @TotalQtySold) AS TotalUnsoldQty,
        @SoldThisWeek AS TotalSoldThisWeek,
        (@TotalQtySold - @TotalQtyInvoiced) AS TotalUninvoicedQty;
END;
');

    -- mkt.SIGGetTaxRateByDate
    EXEC(N'CREATE OR ALTER PROCEDURE [mkt].[SIGGetTaxRateByDate]
    @InputDate DATE
AS
BEGIN
    SET NOCOUNT ON;

    SELECT TOP 1 TaxRate
    FROM TaxRates
    WHERE EffectiveDate <= @InputDate
    ORDER BY EffectiveDate DESC;
END;
');

    -- mkt.SIGManufactureDashboard
    EXEC(N'CREATE OR ALTER PROCEDURE [mkt].[SIGManufactureDashboard] as
----------------------------------------------------------------------------------------------
--1. Create [_etblStockQtys] records where it does not exist with new QTY on SO
EXEC [SIGUpdateEvoSOQty]
----------------------------------------------------------------------------------------------
--3. UPDATE DELQuantities 
EXEC SIGUpdateDelQuantities
----------------------------------------------------------------------------------------------
--5. Update in [DelQuantities] with new QTY

--Select * from [_uvManufactureDashboard]
');

    -- mkt.SIGRemoveCreditNotedInvoice
    EXEC(N'
CREATE OR ALTER PROCEDURE [mkt].[SIGRemoveCreditNotedInvoice] as
--------------------------------------------------------------------------
--1. Remove _btblInvoiceLineLinks

--Select uiIDSOrdTxSTInvLineId,*
Update LIN SET uiIDSOrdTxSTInvLineId = 0
from [UB_UITDRAAI_BDY].dbo._btblInvoiceLines LIN
where EXISTS 
	(
	SElect * from mkt._uvCreditNoteList LST
	where LST.ORDIndex = LIN.iInvoiceID
	)
and uiIDSOrdTxSTInvLineId >0
--------------------------------------------------------------------------
--2. Delete [mkt].[InvoiceLines]
--Select * 
DELETE
from mkt.[InvoiceLines]
where EXISTS 
	(
	SElect * from mkt._uvCreditNoteList LST
	where LST.INVInvoiceIndex = InvoiceHeaderId
	)
--------------------------------------------------------------------------
--3. Delete [mkt].[InvoiceHeader]
--Select *
DELETE
from [mkt].[InvoiceHeader]
where EXISTS 
	(
	SElect * from mkt._uvCreditNoteList LST
	where LST.INVInvoiceIndex = InvoiceIndex
	)
');

    -- mkt.SIGUnlinkConsignment
    EXEC(N'
CREATE OR ALTER PROCEDURE [mkt].[SIGUnlinkConsignment]
    @ConsignmentID VARCHAR(50)
AS
BEGIN
    SET NOCOUNT ON;

    -- Set ConsignmentID to NULL in DeliveryNoteLines
    UPDATE LIN
    SET ConsignmentID = NULL
    FROM [mkt].[DeliveryNoteLines] LIN
    WHERE LIN.ConsignmentID = @ConsignmentID;

    -- Delete from SalesLines based on matching DocketNumbers from MarketDataTrn
    DELETE FROM [mkt].[SalesLines]
    WHERE DocketNumber IN (
        SELECT DocketNumber
        FROM [mkt].[MarketDataTrn]
        WHERE ConsignmentID = @ConsignmentID
    );
END;
');

    -- mkt.SIGUpdateDeliveryNoteLineTotals
    EXEC(N'

CREATE OR ALTER PROCEDURE [mkt].[SIGUpdateDeliveryNoteLineTotals] as
--------------------------------------------------------------------------------------------------------------
--1. Create DeliveryNoteLineTotals TransportCost from [mkt].[DeliveryNoteLines]
--Truncate Table DeliveryNoteLineTotals
--Select * from mtk.[DeliveryNoteLineTotals]
SET IDENTITY_INSERT mkt.[DeliveryNoteLineTotals] ON
INSERT INTO[mkt].[DeliveryNoteLineTotals](
DelLineTotalIndex	,DelLineId	
,DelLineTotalTotalQtySold	,DelLineTotalTotalQtySoldDestr,DelLineTotalTotalQtySoldInv	
,DelLineTotalSalesGrossAmnt	,DelLineTotalSalesGrossAmntDestr,DelLineTotalSalesGrossAmntInv	
,DelLineTotalSalesAmnt	,DelLineTotalSalesAmntDestr,DelLineTotalSalesAmntInv	
,DelLineTotalSalesNettAmnt	,DelLineTotalSalesNettAmntDestr,DelLineTotalSalesNettAmntInv	
,DelLineTotalPackagingCost	,DelLineTotalPackagingCostDestr,DelLineTotalPackagingCostInv	
,DelLineTotalSalesLineWeightKg	,DelLineTotalSalesLineWeightKgDestr,DelLineTotalSalesLineWeightKgInv	
,DelLineTotalSalesLineTransportCostExcl	,DelLineTotalSalesLineTransportCostExclDestr,DelLineTotalSalesLineTransportCostExclInv
)
Select
ROW_NUMBER() OVER (Order by DelLineId)+(Select ISNULL(MAX(DelLineTotalIndex),0) from [mkt].[DeliveryNoteLineTotals]) DelLineTotalIndex
,DelLineId	
,DelLineTotalTotalQtySold,DelLineTotalTotalQtySoldDestr	,DelLineTotalTotalQtySoldInv	
,DelLineTotalSalesGrossAmnt,DelLineTotalSalesGrossAmntDestr,DelLineTotalSalesGrossAmntInv	
,DelLineTotalSalesAmnt,DelLineTotalSalesAmntDestr,DelLineTotalSalesAmntInv	
,DelLineTotalSalesNettAmnt ,DelLineTotalSalesNettAmntDestr,DelLineTotalSalesNettAmntInv	
,DelLineTotalPackagingCost,DelLineTotalPackagingCostDestr,DelLineTotalPackagingCostInv	
,DelLineTotalSalesLineWeightKg,DelLineTotalSalesLineWeightKgDestr,DelLineTotalSalesLineWeightKgInv	
,DelLineTotalSalesLineTransportCostExcl,DelLineTotalSalesLineTransportCostExclDestr,DelLineTotalSalesLineTransportCostExclInv

--Select * 
from
 (
			Select 
			SalesDelLineId DelLineId

			,SUM(SalesQty) DelLineTotalTotalQtySold
			,SUM(CASE WHEN Destroyed = 1 THEN SalesQty ELSE 0 END) DelLineTotalTotalQtySoldDestr
			,SUM(CASE WHEN InvoiceSaleLineIndex is not NULL THEN SalesQty ELSE 0 END) DelLineTotalTotalQtySoldInv

			,SUM(GrossSalesAmnt) DelLineTotalSalesGrossAmnt 
			,SUM(CASE WHEN Destroyed = 1 THEN GrossSalesAmnt ELSE 0 END) DelLineTotalSalesGrossAmntDestr
			,SUM(CASE WHEN InvoiceSaleLineIndex is not NULL THEN GrossSalesAmnt ELSE 0 END) DelLineTotalSalesGrossAmntInv

			,SUM(SalesAmnt) DelLineTotalSalesAmnt
			,SUM(CASE WHEN Destroyed = 1 THEN SalesAmnt ELSE 0 END) DelLineTotalSalesAmntDestr
			,SUM(CASE WHEN InvoiceSaleLineIndex is not NULL THEN SalesAmnt ELSE 0 END) DelLineTotalSalesAmntInv

			,SUM(NettSalesAmnt) DelLineTotalSalesNettAmnt
			,SUM(CASE WHEN Destroyed = 1 THEN NettSalesAmnt ELSE 0 END) DelLineTotalSalesNettAmntDestr
			,SUM(CASE WHEN InvoiceSaleLineIndex is not NULL THEN NettSalesAmnt ELSE 0 END) DelLineTotalSalesNettAmntInv

			,SUM(PackagingCost) DelLineTotalPackagingCost
			,SUM(CASE WHEN Destroyed = 1 THEN PackagingCost ELSE 0 END) DelLineTotalPackagingCostDestr
			,SUM(CASE WHEN InvoiceSaleLineIndex is not NULL THEN PackagingCost ELSE 0 END) DelLineTotalPackagingCostInv

			,SUM(SalesLineWeightKg) DelLineTotalSalesLineWeightKg 
			,SUM(CASE WHEN Destroyed = 1 THEN SalesLineWeightKg ELSE 0 END) DelLineTotalSalesLineWeightKgDestr
			,SUM(CASE WHEN InvoiceSaleLineIndex is not NULL THEN SalesLineWeightKg ELSE 0 END) DelLineTotalSalesLineWeightKgInv

			,SUM(SalesLineTransportCostExcl) DelLineTotalSalesLineTransportCostExcl
			,SUM(CASE WHEN Destroyed = 1 THEN SalesLineTransportCostExcl ELSE 0 END) DelLineTotalSalesLineTransportCostExclDestr
			,SUM(CASE WHEN InvoiceSaleLineIndex is not NULL THEN SalesLineTransportCostExcl ELSE 0 END) DelLineTotalSalesLineTransportCostExclInv
			--Select *
			from [mkt].[SalesLines] SALLIN
			LEFT JOIN (Select InvoiceSaleLineIndex from [mkt].[InvoiceLines])INVLIN on INVLIN.InvoiceSaleLineIndex = SALLIN.SalesLineIndex
			where NOT EXISTS (Select * from [mkt].[DeliveryNoteLineTotals] TOT where SalesDelLineId = DelLineId)
			GROUP BY SalesDelLineId
			)SALES 
SET IDENTITY_INSERT [mkt].[DeliveryNoteLineTotals] OFF

--------------------------------------------------------------------------------------------------------------
--2. Update [mkt].DeliveryNoteLineTotals QtySold from [mkt].[DeliveryNoteLines]
Update DELLINTOT SET 
DelLineTotalTotalQtySold = ISNULL(TotalQtySold, 0)
,DelLineTotalTotalQtySoldDestr = ISNULL(TotalQtySoldDestr, 0)
,DelLineTotalTotalQtySoldInv = ISNULL(TotalQtySoldInv, 0)
--SELECT DelLineTotalTotalQtySold , TotalQtySold,DelLineTotalTotalQtySoldDestr , TotalQtySoldDestr,DelLineTotalTotalQtySoldInv , TotalQtySoldInv
from [mkt].[DeliveryNoteLineTotals] DELLINTOT
LEFT JOIN  (
			Select 
			SalesDelLineId 
			,SUM(SalesQty) TotalQtySold
			,SUM(CASE WHEN Destroyed = 1 THEN SalesQty ELSE 0 END) TotalQtySoldDestr
			,SUM(CASE WHEN InvoiceSaleLineIndex is not NULL THEN SalesQty ELSE 0 END) TotalQtySoldInv
			from [mkt].[SalesLines] SALLIN
			LEFT JOIN (Select InvoiceSaleLineIndex from [mkt].[InvoiceLines])INVLIN on INVLIN.InvoiceSaleLineIndex = SALLIN.SalesLineIndex
			--Where SalesDelLineId = 11785
			GROUP BY SalesDelLineId
			)SALES on SALES.SalesDelLineId = DELLINTOT.DelLineId
where DelLineTotalTotalQtySold <> ISNULL(TotalQtySold, 0)
or DelLineTotalTotalQtySoldDestr <> ISNULL(TotalQtySoldDestr, 0)
or DelLineTotalTotalQtySoldInv <> ISNULL(TotalQtySoldInv, 0)
--------------------------------------------------------------------------------------------------------------
--3. Update [mkt].DeliveryNoteLineTotals SalesGrossAmnt from [mkt].[DeliveryNoteLines]
Update DELLINTOT SET 
DelLineTotalSalesGrossAmnt = SalesGrossAmnt
,DelLineTotalSalesGrossAmntDestr = SalesGrossAmntDestr
,DelLineTotalSalesGrossAmntInv = SalesGrossAmntInv
--SELECT DelLineTotalSalesGrossAmnt , SalesGrossAmnt,DelLineTotalSalesGrossAmntDestr , SalesGrossAmntDestr,DelLineTotalSalesGrossAmntInv , SalesGrossAmntInv
from [mkt].[DeliveryNoteLineTotals] DELLINTOT
JOIN  (
			Select 
			SalesDelLineId 
			,SUM(GrossSalesAmnt) SalesGrossAmnt 
			,SUM(CASE WHEN Destroyed = 1 THEN GrossSalesAmnt ELSE 0 END) SalesGrossAmntDestr
			,SUM(CASE WHEN InvoiceSaleLineIndex is not NULL THEN GrossSalesAmnt ELSE 0 END) SalesGrossAmntInv
			from [mkt].[SalesLines] SALLIN
			LEFT JOIN (Select InvoiceSaleLineIndex from [mkt].[InvoiceLines])INVLIN on INVLIN.InvoiceSaleLineIndex = SALLIN.SalesLineIndex
			GROUP BY SalesDelLineId
			)SALES on SALES.SalesDelLineId = DELLINTOT.DelLineId
where DelLineTotalSalesGrossAmnt <> SalesGrossAmnt
or DelLineTotalSalesGrossAmntDestr <> SalesGrossAmntDestr
or DelLineTotalSalesGrossAmntInv <> SalesGrossAmntInv
--------------------------------------------------------------------------------------------------------------
--4. Update [mkt].DeliveryNoteLineTotals SalesAmnt from [mkt].[DeliveryNoteLines]
--Truncate Table [mkt].DeliveryNoteLineTotals
Update DELLINTOT SET 
DelLineTotalSalesAmnt = SalesAmnt
,DelLineTotalSalesAmntDestr = SalesAmntDestr
,DelLineTotalSalesAmntInv = SalesAmntInv
--SELECT DelLineTotalSalesAmnt , SalesAmnt,DelLineTotalSalesAmntDestr , SalesAmntDestr,DelLineTotalSalesAmntInv , SalesAmntInv
from [mkt].[DeliveryNoteLineTotals] DELLINTOT
JOIN  (
			Select 
			SalesDelLineId 
			,SUM(SalesAmnt) SalesAmnt
			,SUM(CASE WHEN Destroyed = 1 THEN SalesAmnt ELSE 0 END) SalesAmntDestr
			,SUM(CASE WHEN InvoiceSaleLineIndex is not NULL THEN SalesAmnt ELSE 0 END) SalesAmntInv
			from [mkt].[SalesLines] SALLIN
			LEFT JOIN (Select InvoiceSaleLineIndex from [mkt].[InvoiceLines])INVLIN on INVLIN.InvoiceSaleLineIndex = SALLIN.SalesLineIndex
			GROUP BY SalesDelLineId
			)SALES on SALES.SalesDelLineId = DELLINTOT.DelLineId
where DelLineTotalSalesAmnt <> SalesAmnt
or DelLineTotalSalesAmntDestr <> SalesAmntDestr
or DelLineTotalSalesAmntInv <> SalesAmntInv
--------------------------------------------------------------------------------------------------------------
--5. Update [mkt].DeliveryNoteLineTotals SalesNettAmnt from [mkt].[DeliveryNoteLines]
--Truncate Table [mkt].DeliveryNoteLineTotals
Update DELLINTOT SET 
DelLineTotalSalesNettAmnt = SalesNettAmnt
,DelLineTotalSalesNettAmntDestr = SalesNettAmntDestr
,DelLineTotalSalesNettAmntInv = SalesNettAmntInv
--SELECT DelLineTotalSalesNettAmnt , SalesNettAmnt,DelLineTotalSalesNettAmntDestr , SalesNettAmntDestr,DelLineTotalSalesNettAmntInv , SalesNettAmntInv
from [mkt].[DeliveryNoteLineTotals] DELLINTOT
JOIN  (
			Select 
			SalesDelLineId 
			,SUM(NettSalesAmnt) SalesNettAmnt
			,SUM(CASE WHEN Destroyed = 1 THEN NettSalesAmnt ELSE 0 END) SalesNettAmntDestr
			,SUM(CASE WHEN InvoiceSaleLineIndex is not NULL THEN NettSalesAmnt ELSE 0 END) SalesNettAmntInv
			from [mkt].[SalesLines] SALLIN
			LEFT JOIN (Select InvoiceSaleLineIndex from [mkt].[InvoiceLines])INVLIN on INVLIN.InvoiceSaleLineIndex = SALLIN.SalesLineIndex
			GROUP BY SalesDelLineId
			)SALES on SALES.SalesDelLineId = DELLINTOT.DelLineId
where DelLineTotalSalesNettAmnt <> SalesNettAmnt
or DelLineTotalSalesNettAmntDestr <> SalesNettAmntDestr
or DelLineTotalSalesNettAmntInv <> SalesNettAmntInv
--------------------------------------------------------------------------------------------------------------
--6. Update [mkt].DeliveryNoteLineTotals PackagingCostDestr from [mkt].[DeliveryNoteLines]
--Truncate Table [mkt].DeliveryNoteLineTotals
Update DELLINTOT SET 
DelLineTotalPackagingCost = PackagingCost
,DelLineTotalPackagingCostDestr = PackagingCostDestr
,DelLineTotalPackagingCostInv = PackagingCostInv
--Select DelLineTotalPackagingCost , PackagingCost,DelLineTotalPackagingCostDestr , PackagingCostDestr,DelLineTotalPackagingCostInv , PackagingCostInv
from [mkt].[DeliveryNoteLineTotals] DELLINTOT
JOIN  (
			Select 
			SalesDelLineId 
			,SUM(PackagingCost) PackagingCost
			,SUM(CASE WHEN Destroyed = 1 THEN PackagingCost ELSE 0 END) PackagingCostDestr
			,SUM(CASE WHEN InvoiceSaleLineIndex is not NULL THEN PackagingCost ELSE 0 END) PackagingCostInv
			from [mkt].[SalesLines] SALLIN
			LEFT JOIN (Select InvoiceSaleLineIndex from [mkt].[InvoiceLines])INVLIN on INVLIN.InvoiceSaleLineIndex = SALLIN.SalesLineIndex
			GROUP BY SalesDelLineId
			)SALES on SALES.SalesDelLineId = DELLINTOT.DelLineId
where DelLineTotalPackagingCost <> PackagingCost
or DelLineTotalPackagingCostDestr <> PackagingCostDestr
or DelLineTotalPackagingCostInv <> PackagingCostInv
--------------------------------------------------------------------------------------------------------------
--7. Update [mkt].DeliveryNoteLineTotals SalesNettAmnt from [mkt].[DeliveryNoteLines]
--Truncate Table [mkt].DeliveryNoteLineTotals
Update DELLINTOT SET 
DelLineTotalSalesLineWeightKg = SalesLineWeightKg
,DelLineTotalSalesLineWeightKgDestr = SalesLineWeightKgDestr
,DelLineTotalSalesLineWeightKgInv = SalesLineWeightKgInv
--Select DelLineTotalSalesLineWeightKg,SalesLineWeightKg,DelLineTotalSalesLineWeightKgDestr,SalesLineWeightKgDestr,DelLineTotalSalesLineWeightKgInv , SalesLineWeightKgInv
from [mkt].[DeliveryNoteLineTotals] DELLINTOT
JOIN  (
			Select 
			SalesDelLineId 
			,SUM(SalesLineWeightKg) SalesLineWeightKg 
			,SUM(CASE WHEN Destroyed = 1 THEN SalesLineWeightKg ELSE 0 END) SalesLineWeightKgDestr
			,SUM(CASE WHEN InvoiceSaleLineIndex is not NULL THEN SalesLineWeightKg ELSE 0 END) SalesLineWeightKgInv
			--Select *
			from [mkt].[SalesLines] SALLIN
			LEFT JOIN (Select InvoiceSaleLineIndex from [mkt].[InvoiceLines])INVLIN on INVLIN.InvoiceSaleLineIndex = SALLIN.SalesLineIndex
			GROUP BY SalesDelLineId
			)SALES on SALES.SalesDelLineId = DELLINTOT.DelLineId
where DelLineTotalSalesLineWeightKg <> SalesLineWeightKg
or DelLineTotalSalesLineWeightKgDestr <> SalesLineWeightKgDestr
or DelLineTotalSalesLineWeightKgInv <> SalesLineWeightKgInv
--------------------------------------------------------------------------------------------------------------
--8. Update [mkt].DeliveryNoteLineTotals SalesNettAmnt from [mkt].[DeliveryNoteLines]

Update DELLINTOT SET 
DelLineTotalSalesLineTransportCostExcl = SalesLineTransportCostExcl
,DelLineTotalSalesLineTransportCostExclDestr = SalesLineTransportCostExclDestr
,DelLineTotalSalesLineTransportCostExclInv = SalesLineTransportCostExclInv
--Select DelLineTotalSalesLineTransportCostExcl,SalesLineTransportCostExcl,DelLineTotalSalesLineTransportCostExclDestr,SalesLineTransportCostExclDestr,DelLineTotalSalesLineTransportCostExclInv , SalesLineTransportCostExclInv
from [mkt].[DeliveryNoteLineTotals] DELLINTOT
JOIN  (
			Select 
			SalesDelLineId 
			,SUM(SalesLineTransportCostExcl) SalesLineTransportCostExcl
			,SUM(CASE WHEN Destroyed = 1 THEN SalesLineTransportCostExcl ELSE 0 END) SalesLineTransportCostExclDestr
			,SUM(CASE WHEN InvoiceSaleLineIndex is not NULL THEN SalesLineTransportCostExcl ELSE 0 END) SalesLineTransportCostExclInv
			--Select *
			from [mkt].[SalesLines] SALLIN
			LEFT JOIN (Select InvoiceSaleLineIndex from [mkt].[InvoiceLines])INVLIN on INVLIN.InvoiceSaleLineIndex = SALLIN.SalesLineIndex
			GROUP BY SalesDelLineId
			)SALES on SALES.SalesDelLineId = DELLINTOT.DelLineId
where DelLineTotalSalesLineTransportCostExcl <> SalesLineTransportCostExcl
or DelLineTotalSalesLineTransportCostExclDestr <> SalesLineTransportCostExclDestr
or DelLineTotalSalesLineTransportCostExclInv <> SalesLineTransportCostExclInv

--------------------------------------------------------------------------------------------------------------
--9. Update DeliveryNoteHeaders Quantities from [mkt].[DeliveryNoteLineTotals]

--,* 
Update HEA SET 
DelQtySold = ISNULL(QtySold,0)
,DelQtyInvoiced = ISNULL(QtyInvoiced,0)
--Select DelIndex,DelQtySold,QtySold,DelQtyInvoiced,QtyInvoiced
from [mkt].[DeliveryNoteHeader] HEA
LEFT JOIN (
		Select 
		LIN.DelHeaderId TotHeaderId
		,SUM(ISNULL(LINTOT.DelLineTotalTotalQtySold,0)) QtySold
		,SUM(ISNULL(LINTOT.DelLineTotalTotalQtySoldInv,0)) QtyInvoiced--,* 
		from [mkt].[DeliveryNoteLineTotals]LINTOT
		JOIN [mkt].DeliveryNoteLines LIN on LIN.DelLineIndex = LINTOT.DelLineId
		GROUP BY LIN.DelHeaderId
		)TOT on TOT.TotHeaderId = HEA.DelIndex
--where DelIndex = 621

where ISNULL(DelQtySold,0) <> ISNULL(QtySold,0)
or ISNULL(DelQtyInvoiced,0) <> ISNULL(QtyInvoiced,0)

--------------------------------------------------------------------------------------------------------------
--10. Update DeliveryNoteHeaders Quantities from [mkt].[DeliveryNoteLineTotals]

UPDATE HEA SET DelIsFullyInvoiced = (CASE WHEN ISNULL(DelQuantityBags,0) = isnULL(DelQtyInvoiced,0) THEN 1 ELSE 0 END)
--Select  DelIndex,DelQuantityBags,DelQtyInvoiced,DelIsFullyInvoiced,CASE WHEN ISNULL(DelQuantityBags,0) = isnULL(DelQtyInvoiced,0) THEN 1 ELSE 0 END as FullyInv
from [mkt].[DeliveryNoteHeader] HEA

');

    -- mkt.SIGUpdateDelQuantities
    EXEC(N'CREATE OR ALTER PROCEDURE [mkt].[SIGUpdateDelQuantities] as
----------------------------------------------------------------------------------------------
--3. CREATE Records where it does not exit in [DelQuantities] with new QTY

INSERT INTO DelQuantities (DelPackhouse	,DellineStockId	,Delivered	,OnSalesOrder	,DeliveredNotInvoiced)
Select ORD.DelPackhouse	,ORD.DellineStockId	,ORD.Delivered	,ORD.OnSalesOrder	,ORD.DeliveredNotInvoiced

from [_uvQtyDeliveredNotInvoiced] ORD
LEFT JOIN DelQuantities ZZ on ZZ.DellineStockId = ORD.DellineStockId and ZZ.DelPackhouse = ORD.DelPackhouse
where ZZ.DellineStockId is NULL
----------------------------------------------------------------------------------------------
--4. Update in [DelQuantities] with new QTY

--Select *
Update ZZ SET Delivered = ORD.Delivered,	OnSalesOrder = ORD.OnSalesOrder	,DeliveredNotInvoiced = ORD.DeliveredNotInvoiced
from DelQuantities ZZ
JOIN  [_uvQtyDeliveredNotInvoiced] ORD on ZZ.DellineStockId = ORD.DellineStockId and ZZ.DelPackhouse = ORD.DelPackhouse
where ZZ.DeliveredNotInvoiced <> ORD.DeliveredNotInvoiced
');

    -- mkt.SIGUpdateEvoSOQty
    EXEC(N'CREATE OR ALTER PROCEDURE [mkt].[SIGUpdateEvoSOQty] as
----------------------------------------------------------------------------------------------
--1. Create [_etblStockQtys] records where it does not exist with new QTY on SO

INSERT INTO [UB_UITDRAAI_BDY].dbo._etblStockQtys(StockID	,WhseID	,LotID	,BinLocationID	,QtyOnHand	,QtyOnSO	,QtyOnPO	,QtyReserved	,QtyToDeliver	,QtyJCWIP	,QtyMFPWIP	,QtyIBTToIssue	,QtyIBTToReceive	,QtyLastGrvCount	,xAttribute	,QtyIBTIssued	,QtyIBTReceived	,_etblStockQtys_iBranchID	,_etblStockQtys_dCreatedDate	,_etblStockQtys_dModifiedDate	,_etblStockQtys_iCreatedBranchID	,_etblStockQtys_iModifiedBranchID	,_etblStockQtys_iCreatedAgentID	,_etblStockQtys_iModifiedAgentID	,_etblStockQtys_iChangeSetID	,_etblStockQtys_Checksum
)

Select 
ORD.DellineStockId StockID,ORD.DelPackhouse WhseID
,0 LotID	,0 BinLocationID	,0 QtyOnHand	,0 QtyOnSO	,0 QtyOnPO	,0 QtyReserved	,0 QtyToDeliver	,0 QtyJCWIP	,0 QtyMFPWIP	
,0 QtyIBTToIssue	,0 QtyIBTToReceive	,0 QtyLastGrvCount	,NULL xAttribute	,0 QtyIBTIssued	,0 QtyIBTReceived	,0 _etblStockQtys_iBranchID	
,NULL _etblStockQtys_dCreatedDate	,NULL _etblStockQtys_dModifiedDate	,NULL _etblStockQtys_iCreatedBranchID	
,NULL _etblStockQtys_iModifiedBranchID	,NULL _etblStockQtys_iCreatedAgentID	,NULL _etblStockQtys_iModifiedAgentID	
,NULL _etblStockQtys_iChangeSetID	,NULL _etblStockQtys_Checksum
--Select *
from [_uvQtyDeliveredNotInvoiced] ORD
--JOIN [mkt].[_uvMarketStockItem] PROD on PROD.StockLink = ORD.UNPStockLink
--JOIN _uvPackhouses PCK on ORD.UNPWarehouseID = PCK.WhseLink
LEFT JOIN [UB_UITDRAAI_BDY].dbo._etblStockQtys QTY on QTY.StockID = ORD.DellineStockId and QTY.WhseID = ORD.DelPackhouse
where QTY.StockID is NULL
and DelPackhouse > 0

----------------------------------------------------------------------------------------------
--2. Update [_etblStockQtys] with new QTY on SO

--Select 
--	StockID,WhseID
--	--,QTY.QtyOnHand,ROUND(OH.QtyOnHand,QuantDec) CalcQtyOnHand
--	,QTY.QtyOnSO ,ROUND(ORD.QtyOnSO,QuantDec)  CalcQtyOnSo
Update QTY SET QtyOnSO = ROUND(ISNULL(ORD.QtyOnSO,0),QuantDec) --QtyOnHand = ROUND(OH.QtyOnHand,QuantDec),
from [UB_UITDRAAI_BDY].dbo._etblStockQtys QTY
CROSS JOIN (Select QuantDec from [UB_UITDRAAI_BDY].dbo.StDfTbl)DFT
--JOIN [dbo].[_uvQtyOnHand] OH on OH.ONHStockLink =  QTY.StockID and OH.ONHWarehouseID = QTY.WhseID
LEFT JOIN _uvOrderQtyOutStanding ORD on ORD.UNPStockLink = QTY.StockID and ORD.UNPWarehouseID = QTY.WhseID
where QTY.QtyOnSO <> ROUND(ISNULL(ORD.QtyOnSO,0),QuantDec) --or QTY.QtyOnHand <> OH.QtyOnHand 

');

    -- mkt.SIGUpdateInvoiceCosts
    EXEC(N'CREATE OR ALTER PROCEDURE [mkt].[SIGUpdateInvoiceCosts] as
--UPDATE Sales Lines with total costs on Invoice

--Select 
--	SALIN.SalesAmnt,NettSalesAmnt--,SALIN.SalesAmnt-NettSalesAmnt Costs
--	,InvoiceGross,InvoiceTotalDeducted,InvoiceTotalDeducted*100/(InvoiceTaxRate+100) InvoiceTotalDeductedExcl
--	,InvoiceGross-(InvoiceTotalDeducted*100/(InvoiceTaxRate+100)) NettExcl
--	,ROUND(	((InvoiceGross-(ISNULL(InvoiceTotalDeducted,0)*100/(InvoiceTaxRate+100)) )/InvoiceGross)*SalesAmnt,2) CalcAmnt
	--,(InvoiceGross-(InvoiceTotalDeducted*100/(InvoiceTaxRate+100)))/InvoiceGross*SalesAmnt)
Update SALIN SET NettSalesAmnt = ROUND(	((InvoiceGross-(ISNULL(InvoiceTotalDeducted,0)*100/(InvoiceTaxRate+100)) )/InvoiceGross)*SalesAmnt,2)
from [mkt].[SalesLines] SALIN
JOIN (Select * from [mkt].[InvoiceLines])INLIN on INLIN.InvoiceSaleLineIndex = SALIN.SalesLineIndex
JOIN  (Select * from [mkt].[InvoiceHeader])INHEA on INHEA.InvoiceIndex = INLIN.InvoiceHeaderId
where ROUND(NettSalesAmnt,2) <> ROUND(	((InvoiceGross-(ISNULL(InvoiceTotalDeducted,0)*100/(InvoiceTaxRate+100)) )/InvoiceGross)*SalesAmnt,2) 
');

    -- mkt.SIGUpdateMarketFromEvoInvoices
    EXEC(N'CREATE OR ALTER PROCEDURE [mkt].[SIGUpdateMarketFromEvoInvoices] as
-------------------------------------------------------------------------------------------------------
--1. Update Sales Lines with with values in updated invoices in _btblInvoiceLines

UPDATE SALLIN SET SalesPrice = fUnitPriceExcl,GrossSalesAmnt = EvoGrossAmnt,DiscountPercent  = ROUND(EvoDiscountPercent,2),DiscountAmnt = ROUND(EvoDiscountAmnt,2),SalesAmnt = EvoSalesAmnt ,PackagingCost = ROUND(EvoPackagingCost,4)
--Select 	InvoiceLineIndex,SalesLineIndex,INVHEA.InvoiceEvoInvNumber,INVHEA.InvoiceEvoSONumber	,InvoiceEvoExtOrder	,SalesPrice,fUnitPriceExcl EvoPriceExcl	,GrossSalesAmnt, EvoGrossAmnt,DiscountPercent , ROUND(EvoDiscountPercent,2) EvoDiscountPercent,DiscountAmnt, ROUND(EvoDiscountAmnt,2)	,SalesAmnt, EvoSalesAmnt	,PackagingCost,ROUND(EvoPackagingCost,4) EvoPackagingCost
from [mkt].[SalesLines] SALLIN
JOIN (Select * from [mkt].[InvoiceLines])INVLIN on INVLIN.InvoiceSaleLineIndex = SALLIN.SalesLineIndex
JOIN (Select * from [mkt].[InvoiceHeader])INVHEA on INVHEA.InvoiceIndex = INVLIN.InvoiceHeaderId
JOIN 
		(
		Select 
			uiIDSOrdTxSTInvLineId
			,InvNumber,OrderNum
			,cDescription,fQtyLastProcess,fUnitPriceExcl,fUnitCost*fQtyLastProcess EvoPackagingCost 
			,fQtyLastProcessLineTotExclNoDisc EvoGrossAmnt
			,fQtyLastProcessLineTotExcl EvoSalesAmnt
			,fQuantityLineTotExclNoDisc-fQuantityLineTotExcl EvoDiscountAmnt
			,fLineDiscount EvoDiscountPercent
		from [UB_UITDRAAI_BDY].dbo._btblInvoiceLines LIN
		JOIN (
					Select AutoIndex,InvNumber,OrderNum from [UB_UITDRAAI_BDY].dbo.InvNum
					where DocType = 4
					and DocState = 4
					--and OrderNum = ''UIT-SO10710''
					--and InvNumber = ''UIT-INV9284''
					)NUM on NUM.AutoIndex = LIN.iInvoiceID
		--where LIN. uiIDSOrdTxSTInvLineId =  6230
		)LIN on LIN.uiIDSOrdTxSTInvLineId = INVLIN.InvoiceLineIndex and InvNumber = InvoiceEvoInvNumber

where SalesAmnt <>	EvoSalesAmnt
or ISNULL(PackagingCost,0)<>ROUND(EvoPackagingCost,4)

-------------------------------------------------------------------------------------------------------
--2. Update Invoice Headers with commission values in updated invoices in _btblInvoiceLines
UPDATE INVHEA SET InvoiceGross = ISNULL(EvoGrossAmntIncl,0),InvoiceTotalDeducted = ISNULL(TotalCommIncl,0),InvoiceMarketCommIncl = ISNULL(MarketCommIncl,0),InvoiceAgentCommIncl = ISNULL(AgentCommIncl,0),InvoiceOtherCostsIncl = ISNULL(OtherCommIncl,0),InvoiceMarketCommExcl = ISNULL(MarketCommExcl,0),InvoiceAgentCommExcl = ISNULL(AgentCommExcl,0),InvoiceOtherCostsExcl = ISNULL(OtherCommExcl,0)
--Select InvoiceEvoSONumber	,InvoiceEvoInvNumber	,InvoiceEvoExtOrder,InvoiceGross,EvoGrossAmntIncl	,InvoiceTotalDeducted	,TotalCommIncl,InvoiceMarketCommIncl	,MarketCommIncl,InvoiceAgentCommIncl	,AgentCommIncl,InvoiceOtherCostsIncl	,OtherCommIncl,InvoiceMarketCommExcl	,MarketCommExcl,InvoiceAgentCommExcl	,AgentCommExcl,InvoiceOtherCostsExcl	,OtherCommExcl
from [mkt].[InvoiceHeader] INVHEA
--where InvoiceDelNoteNo = ''22980''
JOIN
(
Select 
	iInvoiceID,InvNumber,OrderNum
	,SUM(CASE WHEN cDescription not in (''Commission Agent'',''Commission Market'',''Commission Other'') 
	THEN fQtyLastProcessLineTotInclNoDisc ELSE 0 END) EvoGrossAmntIncl
	,SUM(CASE WHEN cDescription not in (''Commission Agent'',''Commission Market'',''Commission Other'') 
	THEN fQtyLastProcessLineTotExclNoDisc ELSE 0 END) EvoGrossAmntExcl
	,SUM(CASE WHEN cDescription not in (''Commission Agent'',''Commission Market'',''Commission Other'') 
	THEN fQtyLastProcessLineTotIncl ELSE 0 END) EvoSalesAmntIncl
	,SUM(CASE WHEN cDescription not in (''Commission Agent'',''Commission Market'',''Commission Other'') 
		THEN fQtyLastProcessLineTotExcl ELSE 0 END) EvoSalesAmntExcl

	,-SUM(CASE WHEN cDescription in (''Commission Agent'',''Commission Market'',''Commission Other'') 
		THEN fQtyLastProcessLineTotExcl ELSE 0 END) TotalCommExcl
	,-SUM(CASE WHEN cDescription in (''Commission Agent'') 
		THEN fQtyLastProcessLineTotExcl ELSE 0 END) AgentCommExcl
	,-SUM(CASE WHEN cDescription in (''Commission Market'') 
		THEN fQtyLastProcessLineTotExcl ELSE 0 END) MarketCommExcl
	,-SUM(CASE WHEN cDescription in (''Commission Other'') 
		THEN fQtyLastProcessLineTotExcl ELSE 0 END) OtherCommExcl

	,-SUM(CASE WHEN cDescription in (''Commission Agent'',''Commission Market'',''Commission Other'') 
		THEN fQtyLastProcessLineTotIncl ELSE 0 END) TotalCommIncl
	,-SUM(CASE WHEN cDescription in (''Commission Agent'') 
		THEN fQtyLastProcessLineTotIncl ELSE 0 END) AgentCommIncl
	,-SUM(CASE WHEN cDescription in (''Commission Market'') 
		THEN fQtyLastProcessLineTotIncl ELSE 0 END) MarketCommIncl
	,-SUM(CASE WHEN cDescription in (''Commission Other'') 
		THEN fQtyLastProcessLineTotIncl ELSE 0 END) OtherCommIncl

--Select *
from [UB_UITDRAAI_BDY].dbo._btblInvoiceLines LIN
		JOIN (
					Select AutoIndex,InvNumber,OrderNum from [UB_UITDRAAI_BDY].dbo.InvNum
					where DocType = 4
					and DocState = 4
					--and OrderNum = ''UIT-SO10710''
				--	and InvNumber = ''UIT-SO10711''
					)NUM on NUM.AutoIndex = LIN.iInvoiceID
--where cDescription in (''Commission Agent'',''Commission Market'',''Commission Other'')
GROUP BY iInvoiceID,InvNumber,OrderNum
) EVO on EVO.InvNumber = InvoiceEvoInvNumber
where InvoiceMarketCommExcl is NULL
or InvoiceGross <> ISNULL(EvoGrossAmntIncl,0)
or InvoiceTotalDeducted <> ISNULL(TotalCommIncl,0)


');

    -- mkt.SIGUpdatePackagingCost
    EXEC(N'CREATE OR ALTER PROCEDURE [mkt].[SIGUpdatePackagingCost] as
-----------------------------------------------------------------------------------------------------
--1. Update DelLine

Update ZZ SET DelLinePackagingCost = ISNULL(ROUND(DelLineQuantityBags*AverageCost,4),0) 
--Select *
from [mkt].[DeliveryNoteLines] ZZ
JOIN (Select StockLink,AverageCost from [mkt].[_uvMarketStockItem])PROD on PROD.StockLink = ZZ.DelLineStockId
where DelLinePackagingCost is NULL



-----------------------------------------------------------------------------------------------------
--2. Update SalesLine

Update ZZ SET PackagingCost = ISNULL(ROUND(SalesQty*AverageCost,4),0) 
--Select SalesStockId,PackagingCost,ISNULL(ROUND(SalesQty*AverageCost,4),0) NewPackagingCost
from SalesLines ZZ
JOIN (Select StockLink,AverageCost from [mkt].[_uvMarketStockItem])PROD on PROD.StockLink = ZZ.SalesStockId
where PackagingCost is NULL
');

    -- mkt.SIGUpdateProcessedAgentAccount
    EXEC(N'



CREATE OR ALTER PROCEDURE [mkt].[SIGUpdateProcessedAgentAccount]
    @DelNoteNumber       VARCHAR(20),
    @NewAgentId INT
AS
BEGIN
    SET NOCOUNT ON;

    --DECLARE @NewAgentId INT;

    -- Lookup new agent''s DCLink
    --SELECT @NewAgentId = DCLink
    --FROM [mkt].[_uvMarketAgent]
    --WHERE Account = @NewAgentAccount;

    --IF @NewAgentId IS NULL
    --BEGIN
    --    RAISERROR(''Agent account %s not found in _uvMarketAgent.'', 16, 1, @NewAgentAccount);
    --    RETURN;
    --END;

    ----------------------------------------------------------------------------------------------------------------
    -- 1. Update DeliveryNoteHeader
    UPDATE DELHEA
    SET DeliClientId = @NewAgentId
    FROM [mkt].[DeliveryNoteHeader] DELHEA
    --JOIN [mkt].[_uvMarketAgent] AGENT ON AGENT.DCLink = DELHEA.DeliClientId
    --JOIN [mkt].[InvoiceHeader] INVHEA ON INVHEA.InvoiceDelNoteId = DELHEA.DelIndex
    WHERE DELHEA.DelNoteNo = @DelNoteNumber;

    ----------------------------------------------------------------------------------------------------------------
    -- 2. Update InvNum
    UPDATE NUM
    SET AccountID = @NewAgentId
    FROM [UB_UITDRAAI_BDY].dbo.InvNum NUM
    JOIN (
        SELECT INVHEA.InvoiceEvoSONumber
        --FROM [mkt].[DeliveryNoteHeader] DELHEA
        --JOIN [mkt].[_uvMarketAgent] AGENT ON AGENT.DCLink = DELHEA.DeliClientId
        FROM [mkt].[InvoiceHeader] INVHEA --ON INVHEA.InvoiceDelNoteId = DELHEA.DelIndex
        WHERE INVHEA.InvoiceDelNoteNo = @DelNoteNumber
    ) FERM ON FERM.InvoiceEvoSONumber = NUM.OrderNum;

    ----------------------------------------------------------------------------------------------------------------
    -- 3. Update PostST

    UPDATE ST
    SET DrCrAccount = @NewAgentId
    FROM [UB_UITDRAAI_BDY].dbo.PostST ST
    JOIN (
        SELECT INVHEA.InvoiceEvoSONumber
        --FROM [mkt].[DeliveryNoteHeader] DELHEA
        --JOIN [mkt].[_uvMarketAgent] AGENT ON AGENT.DCLink = DELHEA.DeliClientId
        FROM [mkt].[InvoiceHeader] INVHEA --ON INVHEA.InvoiceDelNoteId = DELHEA.DelIndex
        WHERE INVHEA.InvoiceDelNoteNo = @DelNoteNumber
    ) FERM ON FERM.InvoiceEvoSONumber = ST.Order_No;

    ----------------------------------------------------------------------------------------------------------------
    -- 4. Update PostGL
    UPDATE GL
    SET DrCrAccount = @NewAgentId
    FROM [UB_UITDRAAI_BDY].dbo.PostGL GL
    JOIN (
        SELECT INVHEA.InvoiceEvoSONumber
        --FROM [mkt].[DeliveryNoteHeader] DELHEA
        --JOIN [mkt].[_uvMarketAgent] AGENT ON AGENT.DCLink = DELHEA.DeliClientId
        FROM [mkt].[InvoiceHeader] INVHEA --ON INVHEA.InvoiceDelNoteId = DELHEA.DelIndex
        WHERE INVHEA.InvoiceDelNoteNo = @DelNoteNumber
    ) FERM ON FERM.InvoiceEvoSONumber = GL.Order_No;

    ----------------------------------------------------------------------------------------------------------------
    -- 5. Update PostAR
    UPDATE AR
    SET AccountLink = @NewAgentId
    FROM [UB_UITDRAAI_BDY].dbo.PostAR AR
    JOIN (
        SELECT INVHEA.InvoiceEvoSONumber
        --FROM [mkt].[DeliveryNoteHeader] DELHEA
        --JOIN [mkt].[_uvMarketAgent] AGENT ON AGENT.DCLink = DELHEA.DeliClientId
        FROM [mkt].[InvoiceHeader] INVHEA --ON INVHEA.InvoiceDelNoteId = DELHEA.DelIndex
        WHERE INVHEA.InvoiceDelNoteNo = @DelNoteNumber
    ) FERM ON FERM.InvoiceEvoSONumber = AR.Order_No;

	------------------------------------------------------------------------------------------------------
	--6. Update Invoice Header
	UPDATE InvoiceHeader
    SET InvoiceiClientId = @NewAgentId
    FROM [mkt].[InvoiceHeader]
    WHERE InvoiceDelNoteNo = @DelNoteNumber;
END;
');

    -- mkt.SIGUpdateProductStockItemDescriptions
    EXEC(N'CREATE OR ALTER PROCEDURE [mkt].[SIGUpdateProductStockItemDescriptions] as
--Select 
--	ProductStockItemCode
--	,Crop	,CropDescription
--	,Variety,VarietyDescription	
--	,Class	,ProductClassDescription
--	,Mass	,ProductWeightDescription
--	,Size	,ProductSizeDescription
--	,Brand,ProductBrandDescription
Update STK SET Crop = CropDescription,Variety = VarietyDescription,Class = ProductClassDescription,Mass = ProductWeightDescription,Size = ProductSizeDescription,Brand = ProductBrandDescription
from [mkt].[ProductStockItem] STK
LEFT JOIN agr.Crop C on STK.CropId = C.IdCrop
LEFT JOIN [mkt].[ProductWeight] WEI on STK.ProductWeightIndex = WEI.ProductWeightIndex
LEFT JOIN [mkt].[ProductClass] CLS on STK.ProductClassIndex = CLS.ProductClassIndex
LEFT JOIN [mkt].[ProductSize] SIZ on STK.ProductSizeIndex = SIZ.ProductSizeIndex
LEFT JOIN agr.Variety VAR on STK.VarietyId = VAR.IdVariety
LEFT JOIN [mkt].[ProductBrand] BRN on STK.ProductBrandIndex = BRN.ProductBrandIndex
WHERE ISNULL(Crop,'''')<>CropDescription
OR ISNULL(Variety,'''')<>VarietyDescription	
OR ISNULL(Class,'''')	<> ProductClassDescription
OR ISNULL(Mass,'''') <> ProductWeightDescription
OR ISNULL(Class,'''')	<> ProductClassDescription
OR ISNULL(Size,'''') <> ProductSizeDescription
OR ISNULL(Brand,'''') <> ProductBrandDescription
');

    -- mkt.SIGUpdateWeightTransport
    EXEC(N'
CREATE OR ALTER PROCEDURE [mkt].[SIGUpdateWeightTransport] as
---------------------------------------------------------------------------------------
--1. Update Deliverynotelines weight from _uvMarketStockItem

--Select * from [mkt].[DeliveryNoteHeader]

--Select 
--DelLineIndex,PRD.WeightKgPerUnit,DelLineQuantityBags
--,DelLineWeightKg
--,PRD.WeightKgPerUnit*DelLineQuantityBags
Update LIN SET DelLineWeightKg = PRD.WeightKgPerUnit*DelLineQuantityBags
--Select *
from [mkt].[DeliveryNoteLines] LIN
JOIN [mkt].[_uvMarketStockItem]PRD on PRD.StockLink = LIN.DelLineStockId
where ISNULL(DelLineWeightKg,0) <> PRD.WeightKgPerUnit*DelLineQuantityBags
---------------------------------------------------------------------------------------
--2. Update DeliverynoteHeader weight from DeliveryNoteLines

--SElect DelWeightKg,DelLineWeightKg,*
UPDATE HEA SET DelWeightKg = DelLineWeightKg
from [mkt].[DeliveryNoteHeader]HEA
JOIN (
		Select DelHeaderId ,SUM(DelLineWeightKg)DelLineWeightKg
		from [mkt].[DeliveryNoteLines]
		GROUP BY DelHeaderId
		)LIN on LIN.DelHeaderId = HEA.DelIndex
where ISNULL(DelWeightKg,0) <> DelLineWeightKg
---------------------------------------------------------------------------------------
--3. Update DeliverynoteLines Transport cost proportionally to the weight from DeliveryNoteHeader

--Select DelLineWeightKg,DelWeightKg,ISNULL(DelTransportCostExcl,0) DelTransportCostExcl,DelLineWeightKg/DelWeightKg*ISNULL(DelTransportCostExcl,0) LineTransportCost
Update LIN SET DelLineTransportCostExcl = DelLineWeightKg/DelWeightKg*ISNULL(DelTransportCostExcl,0)
--Select *
from [mkt].[DeliveryNoteLines] LIN
JOIN [mkt].[DeliveryNoteHeader] HEA on HEA.DelIndex = LIN.DelHeaderId
where ISNULL(DelLineTransportCostExcl,0) <> DelLineWeightKg/DelWeightKg*ISNULL(DelTransportCostExcl,0)

---------------------------------------------------------------------------------------
--5. Update SalesLines Weights from [mkt].[_uvMarketStockItem]
--Select SalesQty,PRD.WeightKgPerUnit,SalesLineWeightKg,SalesQty*PRD.WeightKgPerUnit NewSalesWeight,* 
Update SAL SET SalesLineWeightKg = SalesQty*PRD.WeightKgPerUnit
from [mkt].[SalesLines] SAL
JOIN _uvMarketStockItem PRD on PRD.StockLink = SalesStockId
where ISNULL(SalesLineWeightKg,0) <> SalesQty*PRD.WeightKgPerUnit

---------------------------------------------------------------------------------------
--6. Update SalesLines TransportCost from [DeliveryNoteLines]

--Select 
--	SalesLineTransportCostExcl,SalesLineWeightKg,DelLineWeightKg	,DelLineTransportCostExcl
--	,DelLineTransportCostExcl/DelLineWeightKg*SalesLineWeightKg NewSalesLineWeight
--	,* 
--Select *
UPDATE SALLIN
SET SalesLineTransportCostExcl =
       DelLineTransportCostExcl / NULLIF(DelLineWeightKg, 0) * SalesLineWeightKg
FROM [mkt].[SalesLines] SALLIN
JOIN [mkt].[DeliveryNoteLines] DELLIN 
    ON DELLIN.DelLineIndex = SALLIN.SalesDelLineId
WHERE ISNULL(SalesLineTransportCostExcl, 0) <>
      DelLineTransportCostExcl / NULLIF(DelLineWeightKg, 0) * SalesLineWeightKg;


--Select * from [DeliveryNoteLines]


');

    -- mkt.usp_LogProjectChanges
    EXEC(N'CREATE OR ALTER PROCEDURE [mkt].[usp_LogProjectChanges]
    @DelNoteNo       VARCHAR(20),
    @OldProjectCode  VARCHAR(20),
    @NewProjectCode  VARCHAR(20),
    @Username        VARCHAR(50)
AS
BEGIN
    SET NOCOUNT ON;

    -- Get project IDs
    DECLARE @OldProjectId INT = (
        SELECT ProjectLink 
        FROM [UB_UITDRAAI_BDY].dbo.Project 
        WHERE ProjectCode = @OldProjectCode
    );
    DECLARE @NewProjectId INT = (
        SELECT ProjectLink 
        FROM [UB_UITDRAAI_BDY].dbo.Project 
        WHERE ProjectCode = @NewProjectCode
    );

    IF @OldProjectId IS NULL OR @NewProjectId IS NULL
        THROW 50010, ''The old or new project code could not be resolved.'', 1;

    -------------------------------------------------------------------
    -- 1) Update Delivery Note Lines
    -------------------------------------------------------------------
    DECLARE @ChangedDelLines TABLE (DelLineId INT);
    DECLARE @LineMap TABLE (
        DelLineId INT PRIMARY KEY,
        NewBlockSeasonId INT NULL,
        CandidateCount INT NOT NULL
    );

    INSERT INTO @LineMap (DelLineId, NewBlockSeasonId, CandidateCount)
    SELECT
        DELLIN.DelLineIndex,
        MIN(NewBS.IdBlockSeason),
        COUNT(NewBS.IdBlockSeason)
    FROM mkt.DeliveryNoteLines DELLIN
    JOIN mkt.DeliveryNoteHeader DELHEA
      ON DELHEA.DelIndex = DELLIN.DelHeaderId
    JOIN agr.BlockSeasons OldBS
      ON OldBS.IdBlockSeason = DELLIN.DelLineBlockSeasonId
    LEFT JOIN agr.BlockSeasons NewBS
      ON NewBS.BSProjectId = @NewProjectId
     AND NewBS.BSIsActive = 1
     AND NewBS.BSSeasonYear = OldBS.BSSeasonYear
     AND ISNULL(NewBS.BSCropId, -1) = ISNULL(OldBS.BSCropId, -1)
     AND ISNULL(NewBS.BSVarietyId, -1) = ISNULL(OldBS.BSVarietyId, -1)
     AND ISNULL(NewBS.BSBlockNo, '''') = ISNULL(OldBS.BSBlockNo, '''')
     AND ISNULL(NewBS.BSFarmId, -1) = ISNULL(OldBS.BSFarmId, -1)
     AND ISNULL(NewBS.BSFieldId, -1) = ISNULL(OldBS.BSFieldId, -1)
    WHERE DELHEA.DelNoteNo = @DelNoteNo
      AND OldBS.BSProjectId = @OldProjectId
    GROUP BY DELLIN.DelLineIndex;

    IF EXISTS (SELECT 1 FROM @LineMap WHERE CandidateCount <> 1)
        THROW 50011, ''Each affected delivery line must have exactly one matching active BlockSeason under the new project.'', 1;

    UPDATE DELLIN
    SET DELLIN.DelLineBlockSeasonId = LineMap.NewBlockSeasonId
    OUTPUT inserted.DelLineIndex INTO @ChangedDelLines(DelLineId)
    FROM mkt.DeliveryNoteLines DELLIN
    JOIN @LineMap LineMap ON LineMap.DelLineId = DELLIN.DelLineIndex;

    INSERT INTO mkt.ZZSalesOrderChangesLog (Narrative, Username)
    SELECT CONCAT(
               ''DeliveryLineId '', DelLineId,
               '' changed from Project '', @OldProjectCode,
               '' to '', @NewProjectCode,
               '' (DelNoteNo='', @DelNoteNo, '')''
           ),
           @Username
    FROM @ChangedDelLines;

    -------------------------------------------------------------------
    -- 2) Update _btblInvoiceLines
    -------------------------------------------------------------------
    DECLARE @ChangedInvLines TABLE (InvoiceLineId INT);

    UPDATE EVO
    SET EVO.iLineProjectID = @NewProjectId
    OUTPUT inserted.IdInvoiceLines INTO @ChangedInvLines(InvoiceLineId)
    FROM [UB_UITDRAAI_BDY].dbo._btblInvoiceLines EVO
    JOIN mkt.InvoiceLines INVLIN 
          ON EVO.uiIDSOrdTxSTInvLineId = INVLIN.InvoiceLineIndex 
    JOIN mkt.SalesLines SALLIN 
          ON INVLIN.InvoiceSaleLineIndex = SALLIN.SalesLineIndex
    JOIN mkt.DeliveryNoteLines DELLIN 
          ON SALLIN.SalesDelLineId = DELLIN.DelLineIndex
    JOIN @LineMap LineMap
          ON LineMap.DelLineId = DELLIN.DelLineIndex
    JOIN mkt.DeliveryNoteHeader DELHEA 
          ON DELHEA.DelIndex = DELLIN.DelHeaderId
    WHERE DELHEA.DelNoteNo = @DelNoteNo
      AND EVO.iLineProjectID = @OldProjectId;

    INSERT INTO mkt.ZZSalesOrderChangesLog (Narrative, Username)
    SELECT CONCAT(
               ''InvoiceLineId '', InvoiceLineId,
               '' changed project from '', @OldProjectCode,
               '' to '', @NewProjectCode,
               '' (DelNoteNo='', @DelNoteNo, '')''
           ),
           @Username
    FROM @ChangedInvLines;

    -------------------------------------------------------------------
    -- 3) Update PostGL
    -------------------------------------------------------------------
    DECLARE @ChangedGL TABLE (OrderNo VARCHAR(20));

    UPDATE EVOGL
    SET EVOGL.Project = @NewProjectId
    OUTPUT inserted.Order_No INTO @ChangedGL(OrderNo)
    FROM [UB_UITDRAAI_BDY].dbo.PostGL EVOGL
    WHERE EVOGL.Order_No IN (
        SELECT EVOST.Order_No
        FROM [UB_UITDRAAI_BDY].dbo.PostST EVOST
        JOIN mkt.InvoiceLines INVLIN ON EVOST.uiIDSOrdTxSTInvLineId = INVLIN.InvoiceLineIndex  
        JOIN mkt.SalesLines SALLIN ON INVLIN.InvoiceSaleLineIndex = SALLIN.SalesLineIndex
        JOIN mkt.DeliveryNoteLines DELLIN ON SALLIN.SalesDelLineId = DELLIN.DelLineIndex
        JOIN @LineMap LineMap ON LineMap.DelLineId = DELLIN.DelLineIndex
        JOIN mkt.DeliveryNoteHeader DELHEA ON DELHEA.DelIndex = DELLIN.DelHeaderId
        WHERE DELHEA.DelNoteNo = @DelNoteNo
    )
    AND EVOGL.Project = @OldProjectId;

    INSERT INTO mkt.ZZSalesOrderChangesLog (Narrative, Username)
    SELECT CONCAT(
               ''PostGL OrderNo '', OrderNo,
               '' changed project from '', @OldProjectCode,
               '' to '', @NewProjectCode,
               '' (DelNoteNo='', @DelNoteNo, '')''
           ),
           @Username
    FROM @ChangedGL;

    -------------------------------------------------------------------
    -- 4) Update PostST
    -------------------------------------------------------------------
    DECLARE @ChangedST TABLE (OrderNo VARCHAR(20));

    UPDATE EVO
    SET EVO.Project = @NewProjectId
    OUTPUT inserted.Order_No INTO @ChangedST(OrderNo)
    FROM [UB_UITDRAAI_BDY].dbo.PostST EVO
    JOIN mkt.InvoiceLines INVLIN ON EVO.uiIDSOrdTxSTInvLineId = INVLIN.InvoiceLineIndex  
    JOIN mkt.SalesLines SALLIN ON INVLIN.InvoiceSaleLineIndex = SALLIN.SalesLineIndex
    JOIN mkt.DeliveryNoteLines DELLIN ON SALLIN.SalesDelLineId = DELLIN.DelLineIndex
    JOIN @LineMap LineMap ON LineMap.DelLineId = DELLIN.DelLineIndex
    JOIN mkt.DeliveryNoteHeader DELHEA ON DELHEA.DelIndex = DELLIN.DelHeaderId
    WHERE DELHEA.DelNoteNo = @DelNoteNo
      AND EVO.Project = @OldProjectId;

    INSERT INTO mkt.ZZSalesOrderChangesLog (Narrative, Username)
    SELECT CONCAT(
               ''PostST OrderNo '', OrderNo,
               '' changed project from '', @OldProjectCode,
               '' to '', @NewProjectCode,
               '' (DelNoteNo='', @DelNoteNo, '')''
           ),
           @Username
    FROM @ChangedST;
END;
');

    IF EXISTS (
        SELECT 1
        FROM sys.sql_modules sm
        JOIN sys.objects o ON o.object_id = sm.object_id
        JOIN sys.schemas s ON s.schema_id = o.schema_id
        WHERE s.name = N'mkt'
          AND (
                 CHARINDEX(N'ZZDeliveryNoteHeader', sm.definition) > 0
              OR CHARINDEX(N'ZZDeliveryNoteLines', sm.definition) > 0
              OR CHARINDEX(N'ZZDeliveryNoteLineTotals', sm.definition) > 0
              OR CHARINDEX(N'ZZProductStockItem', sm.definition) > 0
              OR CHARINDEX(N'ZZProductBrand', sm.definition) > 0
              OR CHARINDEX(N'ZZProductSize', sm.definition) > 0
              OR CHARINDEX(N'ZZProductClass', sm.definition) > 0
              OR CHARINDEX(N'ZZProductWeight', sm.definition) > 0
              OR CHARINDEX(N'ZZSalesLines', sm.definition) > 0
              OR CHARINDEX(N'ZZInvoiceHeader', sm.definition) > 0
              OR CHARINDEX(N'ZZInvoiceLines', sm.definition) > 0
              OR CHARINDEX(N'ZZMarketDataTrn', sm.definition) > 0
              OR CHARINDEX(N'ZZDelQuantities', sm.definition) > 0
              OR CHARINDEX(N'ZZFreshLinqImport', sm.definition) > 0
              OR CHARINDEX(N'ZZTaxRates', sm.definition) > 0
              OR CHARINDEX(N'ZZProductType', sm.definition) > 0
              OR CHARINDEX(N'_uvMarketProduct', sm.definition) > 0
              OR CHARINDEX(N'ProductTypeIndex', sm.definition) > 0
              OR CHARINDEX(N'ProductIndex', sm.definition) > 0
              OR CHARINDEX(N'DelLineFarmId', sm.definition) > 0
          )
    )
        THROW 50009, 'A Market SQL module still references a legacy Market object or column; migration rolled back.', 1;

    COMMIT TRANSACTION;
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
    THROW;
END CATCH;

SELECT name AS ObjectName, type_desc AS ObjectType
FROM sys.objects
WHERE schema_id = SCHEMA_ID(N'mkt')
  AND name IN (
      N'DeliveryNoteHeader', N'DeliveryNoteLines', N'DeliveryNoteLineTotals',
      N'ProductStockItem', N'ProductBrand', N'ProductSize', N'ProductClass',
      N'ProductWeight', N'SalesLines', N'InvoiceHeader', N'InvoiceLines',
      N'MarketDataTrn', N'DelQuantities', N'FreshLinqImport', N'TaxRates',
      N'_uvMarketStockItem', N'_uvMarketStockItemComm',
      N'_uvMarketStockItemWhseBase', N'_uvMarketStockItemWhse',
      N'MarketDataProductView'
  )
ORDER BY name;

SELECT
    COL_LENGTH(N'mkt.ProductStockItem', N'CropId') AS CropIdExists,
    COL_LENGTH(N'mkt.ProductStockItem', N'VarietyId') AS VarietyIdExists,
    COL_LENGTH(N'mkt.ProductStockItem', N'Crop') AS CropColumnExists,
    COL_LENGTH(N'mkt.ProductStockItem', N'ProductIndex') AS LegacyProductIndexExists,
    COL_LENGTH(N'mkt.ProductStockItem', N'ProductTypeIndex') AS LegacyProductTypeIndexExists,
    COL_LENGTH(N'mkt.ProductStockItem', N'Product') AS LegacyProductColumnExists;

SELECT
    SUM(CASE WHEN p.CropId IS NOT NULL AND c.IdCrop IS NULL THEN 1 ELSE 0 END) AS OrphanedCropIds,
    SUM(CASE WHEN p.VarietyId IS NOT NULL AND v.IdVariety IS NULL THEN 1 ELSE 0 END) AS OrphanedVarietyIds
FROM mkt.ProductStockItem p
LEFT JOIN agr.Crop c ON c.IdCrop = p.CropId
LEFT JOIN agr.Variety v ON v.IdVariety = p.VarietyId;

SELECT name AS DeliveryLinesBlockSeasonForeignKey,
       is_disabled,
       is_not_trusted
FROM sys.foreign_keys
WHERE parent_object_id = OBJECT_ID(N'mkt.DeliveryNoteLines')
  AND referenced_object_id = OBJECT_ID(N'agr.BlockSeasons');