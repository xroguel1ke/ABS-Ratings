"""F2475: the numbers on the spines of the Very Short Introductions (Oxford University Press), read on 2026-12-26 from Wikipedia's 'List of Very Short Introductions books' (804 lines, 1 - 805; 802 and 804 are not in it).
Five kept Hardcover numbers were compared there by hand and agree; Hardcover's 757 for 'Psycholinguistics' is J.R.R. Tolkien in this list. Second source (ThriftBooks' numbered list): 81 numbers compared, all the same; 'Social work' had a wrong author in Wikipedia. One line per book: number|title|authors. A topic written anew by somebody else keeps its number."""
BOOKS = [tuple(x.split('|')) for x in """\
1|Classics|Mary Beard, John Henderson
2|Music|Nicholas Cook
3|Buddhism|Damien Keown
4|Literary Theory|Jonathan Culler
5|Hinduism|Kim Knott
6|Psychology|Gillian Butler, Freda McManus
7|Islam|Malise Ruthven
8|Politics|Kenneth Minogue
9|Theology|David F. Ford
10|Archaeology|Paul Bahn
11|Judaism|Norman Solomon
12|Sociology|Steve Bruce
13|The Koran|Michael Cook
14|The Bible|John Riches
15|Social and Cultural Anthropology|John Monaghan, Peter Just
16|History|John Arnold
17|Roman Britain|Peter Salway
18|The Anglo-Saxon Age|John Blair
19|Medieval Britain|John Gillingham, Ralph A. Griffiths
20|The Tudors|John Guy
21|Stuart Britain|John Morrill
22|Eighteenth-Century Britain|Paul Langford
23|Nineteenth-Century Britain|Christopher Harvie, H. C. G. Matthew
24|Twentieth-Century Britain|Kenneth O. Morgan
25|Heidegger|Michael Inwood
26|Ancient philosophy|Julia Annas
27|Socrates|C. C. W. Taylor
28|Marx|Peter Singer
29|Logic|Graham Priest
30|Descartes|Tom Sorell
31|Machiavelli|Quentin Skinner
32|Aristotle|Jonathan Barnes
33|Hume|A. J. Ayer
33|Hume|James Anthony Harris
34|Nietzsche|Michael Tanner
35|Darwin|Jonathan Howard
36|The European Union|John Pinder, Simon Usherwood
37|Gandhi|Bhikhu Parekh
38|Augustine|Henry Chadwick
39|Intelligence|Ian J. Deary
40|Jung|Anthony Stevens
41|Buddha|Michael Carrithers
42|Paul|E. P. Sanders
43|Continental philosophy|Simon Critchley
44|Galileo|Stillman Drake
45|Freud|Anthony Storr
46|Wittgenstein|A. C. Grayling
47|Indian philosophy|Sue Hamilton
48|Rousseau|Robert Wokler
49|Hegel|Peter Singer
50|Kant|Roger Scruton
51|Cosmology|Peter Coles
52|Drugs|Leslie Iversen
53|Russian literature|Catriona Kelly
54|The French Revolution|William Doyle
55|Philosophy|Edward Craig
56|Barthes|Jonathan Culler
57|Animal rights|David DeGrazia
58|Kierkegaard|Patrick Gardiner
59|Russell|A. C. Grayling
60|Shakespeare|Germaine Greer
60|William Shakespeare|Stanley Wells
61|Clausewitz|Michael Howard
62|Schopenhauer|Christopher Janaway
63|The Russian Revolution|S. A. Smith
64|Hobbes|Richard Tuck
65|World music|Philip V. Bohlman
66|Mathematics|Timothy Gowers
67|Philosophy of science|Samir Okasha
68|Cryptography|Fred Piper, Sean Murphy
69|Quantum Theory|John Polkinghorne
70|Spinoza|Roger Scruton
71|Choice Theory|Michael Allingham
72|Architecture|Andrew Ballantyne
73|Poststructuralism|Catherine Belsey
74|Postmodernism|Christopher Butler
75|Democracy|Bernard Crick
75|Democracy|Naomi Zack
76|Empire|Stephen Howe
77|Fascism|Kevin Passmore
78|Terrorism|Charles Townshend
79|Plato|Julia Annas
80|Ethics|Simon Blackburn
81|Emotion|Dylan Evans
82|Northern Ireland|Marc Mulholland
83|Art Theory|Cynthia Freeland
84|Locke|John Dunn
85|Modern Ireland|Senia Paseta
86|Globalization|Manfred Steger
87|The Cold War|Robert J. McMahon
88|The History of Astronomy|Michael Hoskin
89|Schizophrenia|Chris Frith, Eve C. Johnstone
90|The Earth|Martin Redfern
91|Engels|Terrell Carver
92|British Politics|Tony Wright
93|Linguistics|P. H. Matthews
94|The Celts|Barry Cunliffe
95|Ideology|Michael Freeden
96|Prehistory|Chris Gosden
97|Political philosophy|David Miller
98|Postcolonialism|Robert J.C. Young
99|Atheism|Julian Baggini
100|Evolution|Brian Charlesworth, Deborah Charlesworth
101|Molecules|Philip Ball
102|Art history|Dana Arnold
103|Presocratic Philosophy|Catherine Osborne
104|The Elements|Philip Ball
105|Dada and Surrealism|David Hopkins
106|Egyptian Myth|Geraldine Pinch
107|Christian art|Beth Williamson
108|Capitalism|James Fulcher
109|Particle physics|Frank Close
110|Free will|Thomas Pink
111|Myth|Robert A. Segal
112|Ancient Egypt|Ian Shaw
113|Hieroglyphs|Penelope Wilson
114|Medical ethics|Tony Hope
115|Kafka|Ritchie Robertson
116|Anarchism|Alex Prichard
116|Anarchism|Colin Ward
117|Ancient warfare|Harry Sidebottom
118|Climate change|Mark Maslin
119|Christianity|Linda Woodhead
120|Modern art|David Cottington
121|Consciousness|Susan Blackmore
122|Foucault|Gary Gutting
123|The Spanish Civil War|Helen Graham
124|The Marquis de Sade|John Phillips
125|Habermas|Gordon Finlayson
126|Socialism|Michael Newman
127|Dreaming|J. Allan Hobson
128|Dinosaurs|David Norman
129|Renaissance Art|Geraldine A. Johnson
130|Buddhist ethics|Damien Keown
131|Tragedy|Adrian Poole
132|Sikhism|Eleanor Nesbitt
133|The History of Time|Leofranc Holford-Strevens
134|Nationalism|Steven Grosby
135|The World Trade Organization|Amrita Narlikar
136|Design|John Heskett
137|The Vikings|Julian D. Richards
138|Fossils|Keith Thomson
139|Journalism|Ian Hargreaves
140|The Crusades|Christopher Tyerman
141|Feminism|Margaret Walters
142|Human evolution|Bernard Wood
143|The Dead Sea Scrolls|Timothy Lim
144|The Brain|Michael O'Shea
145|Geophysical and Climate Hazards|Bill McGuire
146|Contemporary art|Julian Stallabrass
147|Philosophy of Law|Raymond Wacks
148|The Renaissance|Jerry Brotton
149|Anglicanism|Mark Chapman
150|The Roman Empire|Christopher Kelly
151|Photography|Steven Edwards
152|Psychiatry|Tom Burns
153|Existentialism|Thomas Flynn
154|The First World War|Michael Howard
155|Fundamentalism|Malise Ruthven
156|Economics|Partha Dasgupta
157|International Migration|Khalid Koser
158|Newton|Rob Iliffe
159|Chaos|Lenny Smith
160|African History|John Parker, Richard Rathbone
161|Racism|Ali Rattansi
162|Kabbalah|Joseph Dan
163|Human Rights|Andrew Clapham
164|International Relations|Paul Wilkinson, Christian Reus-Smit
165|The American Presidency|Charles O. Jones
166|The Great Depression and The New Deal|Eric Rauchway
167|Classical Mythology|Helen Morales
168|The New Testament as Literature|Kyle Keefer
169|American Political Parties and Elections|L. Sandy Maisel
170|Bestsellers|John Sutherland
171|Geopolitics|Klaus Dodds
172|Antisemitism|Steven Beller
173|Game theory|Ken Binmore
174|HIV/AIDS|Alan Whiteside
175|Documentary film|Patricia Aufderheide
176|Modern China|Rana Mitter
177|The Quakers|Pink Dandelion
178|German literature|Nicholas Boyle
179|Nuclear Weapons|Joseph M. Siracusa
180|Law|Raymond Wacks
181|The Old Testament|Michael Coogan
182|Galaxies|John Gribbin
183|Mormonism|Richard Bushman
184|Religion in America|Timothy Beal
185|Geography|John A. Matthews, David T. Herbert
186|The Meaning of Life|Terry Eagleton
187|Sexuality|Veronique Mottier
188|Nelson Mandela|Elleke Boehmer
189|Science and Religion|Thomas Dixon, Adam Shapiro
190|Relativity|Russell Stannard
191|The History of Medicine|William Bynum
192|Citizenship|Richard Bellamy
193|The History of Life|Michael J. Benton
194|Memory|Jonathan K. Foster
195|Autism|Uta Frith
196|Statistics|David J. Hand
197|Scotland|Rab Houston
198|Catholicism|Gerald O'Collins
199|The United Nations|Jussi M. Hanhimäki
200|Free speech|Nigel Warburton
201|The Apocryphal Gospels|Paul Foster
202|Modern Japan|Christopher Goto-Jones
203|Lincoln|Allen C. Guelzo
204|Superconductivity|Stephen J. Blundell
205|Nothing|Frank Close
206|Biography|Hermione Lee
207|The Soviet Union|Stephen Lovell
208|Writing and Script|Andrew Robinson
209|Communism|Leslie Holmes
210|Fashion|Rebecca Arnold
211|Forensic science|Jim Fraser
212|Puritanism|Francis J. Bremer
213|The Reformation|Peter Marshall
214|Thomas Aquinas|Fergus Kerr
215|Deserts|Nick Middleton
216|The Norman Conquest|George Garnett
217|Biblical archaeology|Eric H. Cline
218|The Reagan Revolution|Gil Troy
219|The Book of Mormon|Terryl Givens
220|Islamic History|Adam J. Silverstein
221|Privacy|Raymond Wacks
222|Neoliberalism|Manfred Steger, Ravi K. Roy
223|Progressivism|Walter Nugent
224|Epidemiology|Rodolfo Saracci
225|Information|Luciano Floridi
226|The Laws of Thermodynamics|Peter Atkins
227|Innovation|Mark Dodgson, David Gann
228|Witchcraft|Malcolm Gaskill
229|The New Testament|Luke Timothy Johnson
230|French literature|John D. Lyons
231|Film music|Kathryn Kalinak
232|Druids|Barry Cunliffe
233|German philosophy|Andrew Bowie
234|Advertising|Winston Fletcher
235|Forensic psychology|David Canter
236|Modernism|Christopher Butler
237|Leadership|Keith Grint
238|Christian ethics|D. Stephen Long
239|Tocqueville|Harvey Mansfield
240|Landscapes and Geomorphology|Andrew Goudie, Heather Viles
241|Spanish Literature|Jo Labanyi
242|Diplomacy|Joseph M. Siracusa
243|North American Indians|Theda Perdue, Michael D. Green
244|The U.S. Congress|Donald Ritchie
245|Romanticism|Michael Ferber
246|Utopianism|Lyman Tower Sargent
247|The Blues|Elijah Wald
248|Keynes|Robert Skidelsky
249|English literature|Jonathan Bate
250|Agnosticism|Robin Le Poidevin
251|Aristocracy|William Doyle
252|Martin Luther|Scott H. Hendrix
253|Michael Faraday|Frank A.J.L. James
254|Planets|David A. Rothery
255|Pentecostalism|William K. Kay
256|Humanism|Stephen Law
257|Folk Music|Mark Slobin
258|Late Antiquity|Gillian Clark
259|Genius|Andrew Robinson
260|Numbers|Peter M. Higgins
261|Muhammad|Jonathan A.C. Brown
262|Beauty|Roger Scruton
263|Critical theory|Stephen Eric Bronner
264|Organizations|Mary Jo Hatch
265|Early Music|Thomas Forrest Kelly
266|The Scientific Revolution|Lawrence M. Principe
267|Cancer|Nick James
268|Nuclear power|Maxwell Irvine
269|Paganism|Owen Davies
270|Risk|Baruch Fischhoff, John Kadvany
271|Science fiction|David Seed
272|Herodotus|Jennifer T. Roberts
273|Conscience|Paul Strohm
274|American Immigration|David A. Gerber
275|Jesus|Richard Bauckham
276|Viruses|Dorothy H. Crawford
277|Protestantism|Mark A. Noll
278|Derrida|Simon Glendinning
279|Madness|Andrew T. Scull
280|Developmental biology|Lewis Wolpert
281|Dictionaries|Lynda Mugglestone
282|Global Economic History|Robert C. Allen
283|Multiculturalism|Ali Rattansi
284|Environmental economics|Stephen Smith
285|The Cell|Terence Allen, Graham Cowling
286|Ancient Greece|Paul Cartledge
287|Angels|David Albert Jones
288|Children's literature|Kimberley Reynolds
289|The Periodic Table|Eric R. Scerri
290|Modern France|Vanessa R. Schwartz
291|Reality|Jan Westerhoff
292|The Computer|Darrel Ince
293|The Animal Kingdom|Peter Holland
294|Colonial Latin American Literature|Rolena Adorno
295|Sleep|Steven W. Lockley, Russell G. Foster
296|The Aztecs|David Carrasco
297|The Cultural Revolution|Richard Curt Kraus
298|Modern Latin American Literature|Roberto González Echevarría
299|Magic|Owen Davies
300|Film|Michael Wood
301|The Conquistadors|Matthew Restall, Felipe Fernández-Armesto
302|Chinese literature|Sabina Knight
303|Stem Cells|Jonathan Slack
304|Italian literature|Peter Hainsworth, David Robey
305|The History of Mathematics|Jacqueline Stedall
306|The U.S. Supreme Court|Linda Greenhouse
307|Plague|Paul Slack
308|Russian History|Geoffrey Hosking
309|Engineering|David Blockley
310|Probability|John Haigh
311|Rivers|Nick Middleton
312|Plants|Timothy Walker
313|Anaesthesia|Aidan O'Donnell
314|The Mongols|Morris Rossabi
315|The Devil|Darren Oldridge
316|Objectivity|Stephen Gaukroger
317|Magnetism|Stephen J. Blundell
318|Anxiety|Daniel Freeman, Jason Freeman
319|Australia|Kenneth Morgan
320|Languages|Stephen Anderson
321|Magna Carta|Nicholas Vincent
322|Stars|Andrew King
323|The Antarctic|Klaus Dodds
324|Radioactivity|Claudio Tuniz
325|Trust|Katherine Hawley
326|Metaphysics|Stephen Mumford
327|The Roman Republic|David M. Gwynn
328|Borders|Alexander C. Diener, Joshua Hagen
329|The Gothic|Nick Groom
330|Robotics|Alan Winfield
331|Civil engineering|David Muir Wood
332|The Orchestra|D. Kern Holoman
333|Governance|Mark Bevir
334|American History|Paul S. Boyer
335|Networks|Guido Caldarelli, Michele Catanzaro
336|Spirituality|Philip Sheldrake
337|Work|Stephen Fineman
338|Martyrdom|Jolyon Mitchell
339|Colonial America|Alan Taylor
340|Rastafari|Ennis B. Edmonds
341|Comedy|Matthew Bevis
342|The Avant-Garde|David Cottington
343|Thought|Tim Bayne
344|The Napoleonic Wars|Mike Rapport
345|Medical law|Charles Foster
346|Rhetoric|Richard Toye
347|Education|Gary Thomas
348|Mao|Delia Davin
349|The British Constitution|Martin Loughlin
350|American politics|Richard M. Valelly
351|The Silk Road|James A. Millward
352|Bacteria|Sebastian G. B. Amyes
353|Symmetry|Ian Stewart
354|Marine biology|Philip V. Mladenov
355|The British Empire|Ashley Jackson
356|The Trojan War|Eric H. Cline
357|Malthus|Donald Winch
358|Climate|Mark Maslin
359|The Palestinian–Israeli Conflict|Martin Bunton
360|Happiness|Daniel M. Haybron
361|Diaspora|Kevin Kenny
362|Contemporary Fiction|Robert Eaglestone
363|Modern War|Richard English
364|The Beats|David Sterritt
365|Sociolinguistics|John Edwards
366|Food|John Krebs
367|Fractals|Kenneth Falconer
368|Management|John Hendry
369|International security|Christopher S. Browning
370|Astrobiology|David C. Catling
371|Causation|Stephen Mumford, Rani Lill Anjum
372|Entrepreneurship|Paul Westhead, Mike Wright
373|Tibetan Buddhism|Matthew T. Kapstein
374|The Ancient Near East|Amanda H. Podany
375|American Legal History|G. Edward White
376|Ethnomusicology|Timothy Rice
377|African Religions|Jacob K. Olupona
378|Humour|Noël Carroll
379|Family law|Jonathan Herring
380|The Ice Age|Jamie Woodward
381|Revolutions|Jack A. Goldstone
382|Classical Literature|William Allan
383|Accounting|Christopher Nobes
384|Teeth|Peter S. Ungar
385|Physical chemistry|Peter Atkins
386|Microeconomics|Avinash Dixit
387|Landscape architecture|Ian Thompson
388|The Eye|Michael F. Land
389|The Etruscans|Christopher Smith
390|Nutrition|David Bender
391|Coral Reefs|Charles Sheppard
392|Complexity|John H. Holland
393|Alexander the Great|Hugh Bowden
394|Hormones|Martin Luck
395|Confucianism|Daniel K. Gardner
396|American Slavery|Heather Andrea Williams
397|African American Religion|Eddie S. Glaude Jr.
398|God|John Bowker
399|Genes|Jonathan Slack
400|Knowledge|Jennifer Nagel
401|Structural engineering|David Blockley
402|Theatre|Marvin Carlson
403|Ancient Egyptian Art and Architecture|Christina Riggs
404|The Middle Ages|Miri Rubin
405|Materials|Christopher Hall
406|Minerals|David Vaughan
407|Peace|Oliver P. Richmond
408|Iran|Ali Ansari
409|World War II|Gerhard L. Weinberg
410|Child Psychology|Usha Goswami
411|Sport|Mike Cronin
412|Exploration|Stewart A. Weaver
413|Microbiology|Nicholas P. Money
414|Corporate social responsibility|Jeremy Moon
415|Love|Ronald de Sousa
416|Psychotherapy|Tom Burns, Eva Burns-Lundgren
417|Chemistry|Peter Atkins
418|Human Anatomy|Leslie Klenerman
419|The American West|Stephen Aron
420|American Political History|Donald Critchlow
421|Ritual|Barry Stephenson
422|American Women's History|Susan Ware
423|Dante|Peter Hainsworth, David Robey
424|Ancient Assyria|Karen Radner
425|Plate tectonics|Peter Molnar
426|Corruption|Leslie Holmes
427|Pilgrimage|Ian Reader
428|Taxation|Stephen Smith
429|Crime Fiction|Richard Bradford
430|Microscopy|Terence Allen
431|Forests|Jaboury Ghazoul
432|Social work|Sally Holland, Jonathan Scourfield
433|Infectious Disease|Benjamin Bolker and Marta Wayne
434|Liberalism|Michael Freeden
435|Psychoanalysis|Daniel Pick
436|The American Revolution|Robert J. Allison
437|Byzantium|Peter Sarris
438|Nuclear Physics|Frank Close
439|Social Psychology|Richard J. Crisp
440|Water|John Finney
441|Criminal Justice|Julian V. Roberts
442|Medieval Literature|Elaine Treharne
443|The Enlightenment|John Robertson
444|Mountains|Martin F. Price
445|Philosophy in the Islamic World|Peter Adamson
446|Light|Ian A. Walmsley
447|Algebra|Peter M. Higgins
448|Hermeneutics|Jens Zimmermann
449|International law|Vaughan Lowe
450|Moons|David Rothery
451|Sound|Mike Goldsmith
452|Epicureanism|Catherine Wilson
453|Black holes|Katherine Blundell
454|The Body|Chris Shilling
455|Fungi|Nicolas P. Money
456|The History of Chemistry|William H. Brock
457|Environmental Politics|Andrew Dobson
458|Modern Drama|Kirsten E. Shepherd-Barr
459|The Mexican Revolution|Alan Knight
460|The Founding Fathers|Richard B. Bernstein
461|Hollywood|Peter Decherney
462|Goethe|Ritchie Robertson
463|Medieval Philosophy|John Marenbon
464|Earth System Science|Tim Lenton
465|Slang|Jonathon Green
466|Computer Science|Subrata Dasgupta
467|Shakespeare's Comedies|Bart Van Es
468|The Welfare State|David Garland
469|Crystallography|A. M. Glazer
470|Astrophysics|James Binney
471|The BRICS|Andrew F. Cooper
472|Decolonization|Dane Kennedy
473|Agriculture|Paul Brassley, Richard Soffe
474|Combinatorics|Robin Wilson
475|Adolescence|Peter Smith
476|Isotopes|Rob Ellam
477|Savannas|Peter Furley
478|The Hebrew Bible As Literature|Tod Linafelt
479|The Harlem Renaissance|Cheryl A. Wall
480|Babylonia|Trevor Bryce
481|Learning|Mark Haselgrove
482|Public health|Virginia Berridge
483|Indian Cinema|Ashish Rajadhyaska
484|Public Administration|Stella Z. Theodoulou, Ravi K. Roy
485|Molecular Biology|Aysha Divan, Janice Royds
486|Blood|Christopher Cooper
487|Copernicus|Owen Gingerich
488|Military Justice|Eugene R. Fidell
489|Cognitive Neuroscience|Richard Passingham
490|Leibniz|Maria Rosa Antognazza
491|War and Technology|Alex Roland
492|Pandemics|Christian W. McMillen
493|Translation|Matthew Reynolds
494|Modern Italy|Anna Cento Bull
495|Eugenics|Philippa Levine
496|Ageing|Nancy Pachana
497|Asian American History|Madeline Y. Hsu
498|Home|Michael Allen Fox
499|Calvinism|Jon Balserak
500|Measurement|David J. Hand
501|Telescopes|Geoffrey Cottrell
502|Rocks|Jan Zalasiewicz
503|Banking|John O. S. Wilson, John Goddard
504|Depression|Mary Jane Tacchi, Jan Scott
505|Behavioural Economics|Michelle Baddeley
506|Weather|Storm Dunlop
507|Zionism|Michael Stanislawski
508|Intellectual property|Siva Vaidhyanathan
509|The Industrial Revolution|Robert C. Allen
510|Populism|Cas Mudde, Cristóbal Rovira Kaltwasser
511|Voltaire|Nicholas Cronk
512|Gravity|Timothy Clifton
513|Animal Behaviour|Tristram D. Wyatt
514|Navigation|Jim Bennett
515|The Habsburg Empire|Martyn Rady
516|The Future|Jennifer Gidley
517|Circadian Rhythms|Russell Foster, Leon Kreitzman
518|The Atmosphere|Paul Palmer
519|Infinity|Ian Stewart
520|Organic Chemistry|Graham Patrick
521|Clinical Psychology|Susan Llewellyn, Katie Aafjes-van Doorn
522|Shakespeare's Tragedies|Stanley Wells
523|Military Strategy|Antulio Joseph Echevarria
524|European Union Law|Anthony Arnull
525|Multilingualism|John C. Maher
526|Jewish History|David N. Myers
527|Branding|Robert Jones
528|Pain|Rob Boddice
529|Oceans|Dorrik Stow
530|Utilitarianism|Katarzyna de Lazari-Radek, Peter Singer
531|Freemasonry|Andreas Önnerfors
532|Heredity|John Waller
533|Thinking and Reasoning|Jonathan Evans
534|Shakespeare's Sonnets and Poems|Jonathan F. S. Post
535|Mammals|T. S. Kemp
536|Environmental Law|Elizabeth Fisher
537|Projects|Andrew Davies
538|Perception|Brian J. Rogers
539|Big Data|Dawn E. Holmes
540|Modern India|Craig Jeffrey
541|Miracles|Yujin Nagasawa
542|Analytic Philosophy|Michael Beaney
543|The History of Cinema|Geoffrey Nowell-Smith
544|The Immune System|Paul Klenerman
545|Universities and Colleges|David Palfreyman, Paul Temple
546|Monasticism|Stephen J. Davis
547|Lakes|Warwick F. Vincent
548|The Hellenistic Age|Peter Thonemann
549|The History of Physics|J. L. Heilbron
550|Fairy Tale|Marina Warner
551|The English Language|Simon Horobin
552|Philosophy of Religion|Tim Bayne
553|Organized Crime|Georgios A. Antonopoulos, Georgios Papanicolaou
554|Veterinary Science|James Yeates
555|Applied mathematics|Alain Goriely
556|Comparative Literature|Ben Hutchinson
557|Development|Ian Goldin
558|Anthropocene|Erle C. Ellis
559|Genomics|John M. Archibald
560|Geophysics|William Lowrie
561|Native American Literature|Sean Teuton
562|Southeast Asia|James R. Rush
563|Criminology|Tim Newburn
564|American Naval History|Craig L. Symonds
565|Demography|Sarah Harper
566|The U.S. Constitution|David J. Bodenhamer
567|Decadence|David Weir
568|Sexual Selection|Marlene Zuk, Leigh W Simmons
569|The Holy Roman Empire|Joachim Whaley
570|Stoicism|Brad Inwood
571|Poverty|Philip N. Jefferson
572|Autobiography|Laura Marcus
573|Synthetic Biology|Jamie A. Davies
574|Geology|Jan Zalasiewicz
575|Artificial Intelligence|Margaret A. Boden
576|The Book of Common Prayer|Brian Cummings
577|American Cultural History|Eric Avila
578|Abolitionism|Richard S. Newman
579|The Psychology of Music|Elizabeth Hellmuth Margulis
580|Saints|Simon Yarrow
581|African Politics|Ian Taylor
582|Adam Smith|Christopher J. Berry
583|Glaciation|David J. A. Evans
584|Typography|Paul Luna
585|Environmental ethics|Robin Attfield
586|Napoleon|David A. Bell
587|Modern architecture|Adam Sharr
588|Biometrics|Michael Fairhurst
589|The History of Childhood|James Marten
590|Waves|Mike Goldsmith
591|C. S. Lewis|James Como
592|Mathematical finance|Mark H. A. Davis
593|Identity|Florian Coulmas
594|Charles Dickens|Jenny Hartley
595|Garden History|Gordon Campbell
596|Reptiles|Tom Kemp
597|Film Noir|James Naremore
598|Homer|Barbara Graziosi
599|Matter|Geoff Cottrell
600|Reading|Belinda Jack
601|Concentration Camps|Dan Stone
602|Methodism|William J. Abraham
603|Dyslexia|Margaret J. Snowling
604|Leo Tolstoy|Liza Knapp
605|Extinction|Paul B. Wignall
606|Physics|Sidney Perkowitz
607|The Treaty of Versailles|Michael S. Neiberg
608|Synaesthesia|Julia Simner
609|American Foreign Relations|Andrew Preston
610|Secularism|Andrew Copson
611|Geoffrey Chaucer|David Wallace
612|Nazi Germany|Jane Caplan
613|Scepticism|Duncan Pritchard
614|Poetry|Bernard O'Donoghue
615|Orthodox Christianity|A. Edward Siecienski
616|Aesthetics|Bence Nanay
617|Dynasty|Jeroen Duindam
618|Psychopathy|Essi Viding
619|Philosophy of Biology|Samir Okasha
620|Energy Systems|Nick Jenkins
621|Tides|David George Bowers, Emyr Martyn Roberts
622|Topology|Richard Earl
623|Superstition|Stuart Vyse
624|Country music|Richard Carlin
625|Korea|Michael J. Seth
626|Trigonometry|Glen Van Brummelen
627|Niels Bohr|J. L. Heilbron
628|Albert Camus|Oliver Gloag
629|Federalism|Mark J. Rozell, Clyde Wilcox
630|Aerial Warfare|Frank Ledwidge
631|Renewable Energy|Nick Jelley
632|Prohibition|W. J. Rorabaugh
633|The Abrahamic Religions|Charles L. Cohen
634|Systems Biology|Eberhard O. Voit
635|Reconstruction|Allen C. Guelzo
636|Number theory|Robin Wilson
637|Smell|Matthew Cobb
638|The Sun|Philip Judge
639|Emile Zola|Brian Nelson
640|Fire|Andrew C. Scott
641|The U.S. Civil War|Louis P. Masur
642|American Business History|Walter A. Friedman
643|Dementia|Kathleen Taylor
644|Canada|Donald Wright
645|French Philosophy|Stephen Gaukroger, Knox Peden
646|The Russian Economy|Richard Connolly
647|Biogeography|Mark V. Lomolino
648|The Ghetto|Bryan Cheyette
649|Ecology|Jaboury Ghazoul
650|George Bernard Shaw|Christopher Wixson
651|Philosophical Method|Timothy Williamson
652|Soft Matter|Tom McLeish
653|Ovid|Llewelyn Morgan
654|Modern Brazil|Anthony W. Pereira
655|City Planning|Carl Abbott
656|The Maya|Matthew Restall, Amara Solari
657|American Military History|Joseph T. Glatthaar
658|Montaigne|William M. Hamlin
659|Global Islam|Nile Green
660|Volcanoes|Michael J. Branney, Jan Zalasiewicz
661|Enzymes|Paul Engel
662|Islamic Law|Mashood A. Baderin
663|Marketing|Kenneth Le Meunier-FitzHugh
664|The Virtues|Craig A. Boyd, Kevin Timpe
665|War & Religion|Jolyon Mitchell, Joshua Rey
666|The American South|Charles Reagan Wilson
667|Arbitration|Thomas Schultz, Thomas Grant
668|Philosophy of Physics|David Wallace
669|Religion|Thomas A. Tweed
670|Amphibians|T. S. Kemp
671|Silent Film|Donna Kornhaber
672|Creativity|Vlad Petre Glăveanu
673|Refugees|Gil Loescher
674|Biochemistry|Mark Lorch
675|Samurai|Michael Wert
676|Horror|Darryl Jones
677|Henry James|Susan L. Mizruchi
678|Human Physiology|Jamie A. Davies
679|Competition and Antitrust Law|Ariel Ezrachi
680|Habeas corpus|Amanda Tyler
681|Blasphemy|Yvonne Sherwood
682|Jewish Literature|Ilan Stavans
683|American Intellectual History|Jennifer Ratner-Rosenhagen
684|Time|Jenann Ismael
685|James Joyce|Colin MacCabe
686|The Virgin Mary|Mary Joan Winn Leith
687|The Arctic|Klaus Dodds, Jamie Woodward
688|The Short Story|Andrew Kahn
689|Pakistan|Pippa Virdee
690|American poetry|David Caplan
691|Philosophy of Mind|Barbara Gail Montero
692|The History of Political Thought|Richard Whatmore
693|Planetary Systems|Raymond T. Pierrehumbert
694|Jane Austen|Tom Keymer
695|Geometry|Maciej Dunajski
696|John Stuart Mill|Gregory Claeys
697|Polygamy|Sarah Pearsall
698|Elizabeth Bishop|Jonathan F. S. Post
699|Human Resource Management|Adrian Wilkinson
700|Mary Shelley|Charlotte Gordon
701|Violence|Philip Dwyer
702|Employment Law|David Cabrelli
703|Cognitive Behavioural Therapy|Freda McManus
704|Theodor W. Adorno|Andrew Bowie
705|Ludwig Van Beethoven|Mark Evan Bonds
706|The Spartans|Andrew J. Bayliss
707|Evangelicalism|John G. Stackhouse Jr.
708|Fluid Mechanics|Eric Lauga
709|Insects|Simon Leather
710|Music and Technology|Mark Katz
711|Negotiation|Carrie Menkel-Meadow
712|Evil|Luke Russell
713|The American Judicial System|Charles L. Zelden
714|The History of Computing|Doron Swade
715|Ivan Pavlov|Daniel P. Todes
716|World Mythology|David A. Leeming
717|Hannah Arendt|Dana Villa
718|Gödel's Theorem|A. W. Moore
719|Microbiomes|Angela E. Douglas
720|British Cinema|Charles Barr
721|Anselm|Thomas Williams
722|Condensed Matter Physics|Ross McKenzie
723|Nanotechnology|Philip Moriarty
724|Addiction|Keith Humphreys
725|Vatican II|Shaun Blanchard, Stephen Bullivant
726|Suburbs|Carl Abbott
727|The Jury|Renee Lettow Lerner
728|Japanese Literature|Alan Tansman
729|African American History|Jonathan Scott Holloway
730|The Civil Rights Movement|Thomas C. Holt
731|Ancient Greek and Roman Science|Liba Taub
732|Pseudoscience|Michael D. Gordin
733|Bohemians|David Weir
734|Mathematical Analysis|Richard Earl
735|The History of Emotions|Thomas Dixon
736|Ibn Sīnā (Avicenna)|Peter Adamson
737|Invasive Species|Julie Lockwood, Dustin J. Welbourne
738|Biodiversity Conservation|David W. Macdonald
739|The Victorians|Martin Hewitt
740|Imagination|Jennifer Gosetti-Ferencei
741|Horace|Llewelyn Morgan
742|French Cinema|Dudley Andrew
743|Comparative Law|Sabrina Ragone and Guido Smorto
744|Simone Weil|A. Rebecca Rozelle-Stone
745|The Gulag|Alan Barenberg
746|Gender History|Antoinette Burton
747|Dostoevsky|Deborah Martinsen
748|Surveillance|David Lyon
749|British Architecture|Dana Arnold
750|The Self|Marya Schechtman
751|Faith|Roger Trigg
752|Authoritarianism|James Loxton
753|The Epic|Anthony Welch
754|Marcel Proust|Joshua Landy
755|Thucydides|Jennifer T. Roberts
756|Elections|L. Sandy Maisel, Jennifer A. Yoder
757|J.R.R. Tolkien|Matthew Townend
758|Feminist Philosophy|Katharine Jenkins
759|Sylvia Plath|Heather Clark
760|Civil Wars|Monica Duffy Toft
761|Anthony Trollope|Dinah Birch
762|Russian Politics|Brian D. Taylor
763|The Rule of Law|Aziz Z. Huq
764|Social Science|Alexander Betts
765|Sustainability|Saleem H. Ali
766|Symbiosis|Nancy A. Moran
767|Meaning|Emma Borg and Sarah A. Fisher
768|The Catholic Reformation|James E. Kelly
769|Sophocles|Edith Hall
770|Toleration|Andrew R. Murphy
771|Futurism|Ara H. Merjian
772|Mary Wollstonecraft|E. J. Clery
773|Psycholinguistics|Fernanda Ferreira
774|Jorge Luis Borges|Ilan Stavans
775|Henry David Thoreau|Lawrence Buell
776|George Eliot|Juliette Atkinson
777|Moses Maimonides|Ross Brann
778|Human Geography|Patricia Daley and Ian Klinke
779|Entropy|James Binney
780|Postwar Europe|Richard Bessel
781|Agatha Christie|Gill Plain
782|Cicero|Yelena Baraz
783|Oral History|Douglas A. Boyd
784|Herman Melville|Maurice S. Lee
785|Environmental Justice|Pamela Hill
786|The Iraq Wars|Samuel Helfont
787|Mathematical Biology|Philip K. Maini
788|Neurodiversity|Robert Chapman and Sue Fletcher-Watson
789|Administrative Law|Stephen Thomson
790|Thomas More|Peter Marshall
791|Humanitarianism|Julia F. Irwin
792|Alexander Hamilton|R. B. Bernstein
793|Evolutionary Psychology|Maryanne L. Fisher and T. Joel Wade
794|Decision Making|Stefano Palminteri and Valentin Wyart
795|Walter Benjamin|Eli Zaretsky
796|Moral Responsibility|Paul Russell
797|Aerospace Engineering|John Baker
798|Latinx Literature|Frederick Luis Aldama
799|Black Narratives of Slavery|Robert J. Patterson
800|Rock 'n' Roll|Elijah Wald
801|Contract Law|Mindy Chen-Wishart
803|Chamber Music|Laura Tunbridge
805|Satire|Judith Hawley""".split('\n')]
