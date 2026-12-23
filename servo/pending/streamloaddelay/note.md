**Stop media streams from holding the load event.** A stream does not have to deliver a frame for the page to load. Before, `srcObject` set to a stream without frames delayed the event forever.
