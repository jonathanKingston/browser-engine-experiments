**Keep CSS animations and transitions on elements inside an SVG.** They have no layout box, so they were canceled as not rendered. An animated transform now redraws the SVG.
