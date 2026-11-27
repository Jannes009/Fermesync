IF COL_LENGTH('agr.BlockSeasons', 'BSAllowSprayInstructions') IS NULL
BEGIN
    ALTER TABLE agr.BlockSeasons
    ADD BSAllowSprayInstructions bit NOT NULL
        CONSTRAINT DF_BlockSeasons_BSAllowSprayInstructions DEFAULT (1) WITH VALUES;
END;

IF COL_LENGTH('agr.BlockSeasons', 'BSAllowDeliveryNotes') IS NULL
BEGIN
    ALTER TABLE agr.BlockSeasons
    ADD BSAllowDeliveryNotes bit NOT NULL
        CONSTRAINT DF_BlockSeasons_BSAllowDeliveryNotes DEFAULT (1) WITH VALUES;
END;
