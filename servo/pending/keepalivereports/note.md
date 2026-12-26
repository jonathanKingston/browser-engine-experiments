**Let reports outlive their document.** Reports to `report-to` endpoints and `report-uri` are keepalive requests, so that a document that navigates away right after a violation still sends them.
