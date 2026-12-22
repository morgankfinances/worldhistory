"""Link pass 1: figures in link notes that no endpoint or reference supports, or that conflict with corrected events."""
FIX = []
FIXL = [
 dict(a="Austronesians enter the islands", b="Austronesians settle Madagascar",
   rep=[("The same language family, 8,000 km to the west.", "The same language family, thousands of kilometres to the west across the Indian Ocean.")]),
 dict(a="Tambora eruption", b="Year without a summer",
   rep=[("some 60 million tonnes of sulphur into the stratosphere", "some 55–60 million tonnes of sulphur dioxide into the stratosphere")],
   refs=["self2004"], note="Tambora released 53–58 Tg of SO2 in about 24 hours on 10–11 April 1815.",
   newrefs={'self2004': dict(cit="Self S., Gertisser R., Thordarson T., Rampino M. R. and Wolff J. A. 2004. Magma volume, volatile emissions, and stratospheric aerosols from the 1815 eruption of Tambora. Geophysical Research Letters 31: L20608", url="https://doi.org/10.1029/2004GL020925", kind="article", src="University of Edinburgh research portal",
      abstract="The 1815 eruption yielded 30–33 km3 of magma, smaller than previously thought; from pre- and post-eruption sulphur in the ejecta, Tambora released 53–58 Tg of SO2 within about 24 hours on 10–11 April 1815, with no 'excess sulphur'.")}),
 dict(a="Royal Tombs of Ur", b="Ebla archives",
   rep=[("in use at Ebla in Syria, 900 km up the Euphrates.", "in use at Ebla, far to the north-west in Syria.")]),
 dict(a="Asante kingdom", b="Cocoa farms of the Gold Coast",
   rep=[("and the Gold Coast becomes the world's largest producer.", "and by the 1920s the Gold Coast grows more than half the world's cocoa.")]),
 dict(a="Pacific labour trade to Queensland", b="Australian federation",
   rep=[("About 7,000 are sent home.", "Several thousand are sent home.")]),
]
