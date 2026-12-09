#!/usr/bin/env python3
"""Ingest the client material in ~/mai-drive into content/stories/*.md.

Editorial rules:
  - Lucrezia's docx are finished English copy -> reflowed into paragraphs, bracketed
    image notes ("[archival photo of ...]") dropped.
  - Mai's docx are art briefs -> only the section after "Nội dung web" is published,
    the illustrator notes stay out of the site. Dialect spellings are kept verbatim.
  - One item = one picture + one text (client, Nov 2026). No cluster splitting.
"""
import os, sys, textwrap

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "content", "stories")

# id, lang, author, title, paragraphs
ITEMS = []

ITEMS += [
    ("lucrezia-nuoc", "en", "Lucrezia", "Water", [
        "Vietnamese communities have lived “with-on” the water for generations. Accounts from the late nineteenth century describe Vietnamese settlements that “populate[d] entire villages on the rivers […] forming important colonies.” Water has long shaped the rhythms and movements of floating communities, whose lifeways have been organised around seasonal water flows and fish migrations. These rhythms were significantly disrupted when the government started forcibly relocating all floating communities onto land.",
        "In 2015, the government announced plans to relocate floating communities in selected provinces as part of a broader effort to ‘beautify’ Cambodian cities and waterways. The plan later evolved into a countrywide campaign that began in 2018 and intensified in the lead-up of the Southeast Asian games. Most provinces in Cambodia have been affected or have been told that they will have to move in the next few years. Together with restrictions on fishing, many Vietnamese see these evictions as an attempt to push them out of Cambodia – the government’s way to “kill the Vietnamese.”",
        "Water shapes Vietnamese lifeworlds, social relations, ecologies, and cosmologies. For the ethnic Vietnamese, it has also been a source of life and death. For generations, rivers and lakes sustained families through abundant fishing. But water also carried and buried the bodies of the countless Vietnamese killed during the Lon Nol and Khmer Rouge regimes. A particularly painful memory dates to the Lon Nol period: 150 Vietnamese were rounded up, corralled in a barbed-wired enclosure, and gunned down in Svay Rieng. People still remembered their bodies, hundreds of them, floating down the Mekong River. Their ghosts still inhabit those waters.",
    ]),
    ("lucrezia-ca", "en", "Lucrezia", "Fish", [
        "When Vietnamese communities first moved to Cambodia, the fish in the Tonle Sap and Mekong waters was incredibly abundant. Each day brought a rich catch, enough to feed numerous families and generate a reliable income. This was one of the reasons many Vietnamese returned to Cambodia after the Khmer Rouge: the abundance of the Tonle Sap and Mekong allowed them to earn more than they would ever have in post-war Vietnam, where people struggled to make a living amid difficult economic conditions.",
        "In recent years, however, fish stocks in the Tonle Sap and Mekong have declined dramatically. Some species have become increasingly rare or have disappeared altogether. The government has repeatedly blamed fishing communities for the loss of biodiversity, pointing to overfishing and the environmental impacts of floating villages. These accusations have been used to justify stricter fishing restrictions and the mass eviction of floating villages onto land, both of which have profoundly affected Vietnamese livelihoods and ways of life. By contrast, the government has consistently downplayed or denied the environmental consequences of large-scale development projects, particularly hydropower dams and sand mining operations, which many environmental experts and advocates identify as major drivers of ecological degradation in the Mekong basin.",
    ]),
    ("lucrezia-cua", "en", "Lucrezia", "Door", [
        "In 2018, the Cambodian government launched a nationwide campaign to forcibly relocate floating communities, the vast majority of which are ethnic Vietnamese. The campaign, which gained significant momentum in the lead-up to the 2023 Southeast Asian Games, was justified in the name of environmental protection and the ‘beautification’ of Cambodian cities and waterways.",
        "In some communities, evictions were carried out violently by Cambodian authorities. The police demolished Vietnamese floating houses or forced villagers to dismantle them themselves. They chainsawed pillars, hammered roofs, cut off power cables, destroyed fishing nets and fish cages. Vietnamese villagers who tried to document police violence had their phones destroyed and were threatened with arrest. Little evidence survives of the police brutality in the context of forced evictions. Yet, evictions left plenty of traces. This door is one of them. It captures both the violence of forced evictions, and the resilience of those subjected to them.",
        "After the police left, Vietnamese families collected what was left of their homes – pillars, doors, roofs, window frames – and used them to build their new homes on land. Debris from their old homes thus became a resource to build new ones.",
        "Undeterred by repeated attempts to uproot them and ‘push them out’, the Vietnamese engage in continuous acts repairing, rebuilding, re-rooting to (re)claim Cambodia as their Home.",
    ]),
    ("lucrezia-luoi-danh-ca", "en", "Lucrezia", "Fishing net", [
        "Over the past decade, the Cambodian government has introduced a series of fishing bans aimed at curbing illegal fishing, which has contributed to a steep decline in fish stocks in recent years. While ostensibly targeting large-scale operations, these measures have significantly impacted Vietnamese families who rely on fishing for survival. In response, some fishermen have continued to operate in restricted conservation areas, fish out of season, or use banned nets – actions that in turn expose them to fines or arrest.",
        "Vietnamese fishermen are subject to frequent enforcement actions, including the confiscation or cutting of nets by police. These actions cause significant losses to fishermen, making already precarious livelihoods even harder to sustain.",
    ]),
    ("lucrezia-giay-to", "en", "Lucrezia", "Plastic folder holding identity documents", [
        "Tonle Sap Lake, June 2016 – Dao goes into the back room of his floating home and brings out a plastic folder full of papers – old, new, original or photocopied papers painstakingly collected and laminated to protect them from water. He scatters them on the wooden floor and starts arranging them in chronological order: a Lang Tay (immigration document) from the Sihanouk regime, an acknowledgment of temporary status from 1980, a Cambodian ID card from 1985, voting cards from 1992 and 1998, family and residence books, then again immigration documents and a recent letter from the government informing him that he has been registered as a ‘foreign immigrant’ in Cambodia.",
        "Dao’s collection of documents was a familiar sight before 2018: despite commonplace conflations of statelessness and paperlessness, the Vietnamese in Cambodia have been documented, redocumented, and recategorised multiple times. Vietnamese families reported having ‘made’ multiple papers throughout their lives, although they did not always know what their purpose was. The sprawl of papers and statuses held by the Vietnamese encapsulates the inconsistencies, contradictions, twists and turns that have characterised Cambodia’s categorisation of the minority over time: in the space of five decades, the Vietnamese have gone from having immigration status, to being granted Cambodian citizenship under the Vietnam-led PRK regime, to being again ‘downgraded’ to foreign resident status under Hun Sen.",
        "In 2017, the Cambodian government announced the confiscation and invalidation of all old Cambodian documentation ‘irregularly’ held by the Vietnamese. They presented the move as a necessary step towards addressing immigration issues and ‘stifle the ‘nationalistic politics’ used by the opposition to target the government. The campaign resulted in the revocation of documents from 69,957 ‘foreign nationals’, 69,878 (99.9%) of whom were Vietnamese. The possession of old documentation, including Cambodian national ID cards, was made illegal, and anyone found still using them was threatened with arrest and fines. In exchange for surrendering documents that proved their longstanding presence in Cambodia and their right to Cambodian citizenship, the ethnic Vietnamese were given ‘Permanent Resident Cards’ (PRCs) – plastic ‘yellow cards’ (as they are colloquially referred to) who record their holders as ‘foreign immigrants’.",
        "Despite their name, the PRCs are not permanent: they must be renewed every two years at the extortionate price of USD 60 – a significant amount for households who earn on average USD 5 per day. When they were introduced, Cambodian authorities communicated to the ethnic Vietnamese villages that the PRCs would need to be renewed three times for a total of six years, and that on the seventh year people would become eligible to apply for citizenship. However, nearly ten years later, the ethnic Vietnamese are still being required to renew their PRCs. Rather than creating avenues for citizenship, the substitution of past documents with PRCs erased communities’ longstanding presence in Cambodia while crystallising their status as ‘immigrants’.",
    ]),
    ("lucrezia-tien-dong-duong", "en", "Lucrezia", "Currency from French Indochina", [
        "At the end of the nineteenth century, the French colonial authorities introduced a new currency that could be used across all the countries of Indochina. The 100-piastre note depicts three women wearing the traditional clothing of Laos, Cambodia, and Vietnam, representing the cultural diversity of French Indochina. Some families preserve old currency, passed down from generation to generation – displaying it in cabinets or keeping it in plastic folders. These banknotes have survived multiple displacements, and even the illegalisation of money during the Khmer Rouge regime.",
        "Communities remember little from the French occupation. Although stories from the time are rare, one stands out. It’s a story about Mount Kaep in Kampong Chhnang.",
        "“Kaep” meaning “frog”: the mount takes its name from a frog-shaped stone at its summit. Elders used to say that, in the past, a precious jade stone was embedded in the frog’s head. During the full moon of July, around Vu Lan Day — the day of ghosts and ancestors in the lunar calendar — the frog would croak at night.",
        "When the French arrived, they became interested in the jade. Using a magical knife, they managed to extract it from the frog’s head, leaving behind an empty hole. Since then, the frog has remained silent. Interestingly, the story reverses the colonial gaze by describing the French as cunning and thieving – attributes that they themselves have used to describe the Vietnamese in their attempts to sow animosity among the peoples of Indochina. In Cambodia, the French promoted the myth of the “dirty, thieving Vietnamese” who sought to swallow Cambodian territory. Colonial authorities played a crucial role in crystallising the narrative of Vietnamese invasion that has fuelled anti-Vietnamese sentiments to this day, and which served to justify the very establishment of the French “Protectorate” of Cambodia.",
    ]),
    ("lucrezia-lu-nuoc", "en", "Lucrezia", "Big jar", [
        "In remote relocation sites, Vietnamese communities have limited access to clean water. While they have been allowed to build wells, these are limited and sometimes non-functioning. Families have therefore begun building traditional Cambodian water jars to collect and store water for drinking, cooking, and washing.",
    ]),
    ("lucrezia-vong", "en", "Lucrezia", "Hammock", [
        "In 2018, the Cambodian government began the mass relocation of floating communities onto land. Vietnamese communities were often forcibly evicted with nowhere to go. Other times, they were relocated to remote areas far from the river and therefore from their main source of livelihood. The former UN Special Rapporteur Rhona Smith noted the disparity between Vietnamese relocation sites and the much better resourced sites allocated to floating Khmer and Cham communities.",
        "In some provinces, Vietnamese families who managed to remain close to the river were allocated to areas highly prone to flooding. When the Tonle Sap swells, entire houses become submerged, forcing people to build makeshift wooden platforms to elevate beds and furniture. At this time, hammocks become temporary shelters where people wait for the water levels to lower.",
    ]),
    ("lucrezia-bep-ca-rang", "en", "Lucrezia", "Clay cooking pot", [
        "The conflict along the border between Thailand and Cambodia brought back memories of the fighting and unrest of the Khmer Rouge period, and all the suffering that came with it. As refugees from border areas moved inland, villagers watched trucks full of desperate people who didn’t know when they would be able to return to their homes; they reminded them of themselves fifty years ago. They helped refugees how they could, by donating food or small amounts of money. But they also prepared for the possibility of war.",
        "Multiple displacements left people in a lingering state of alert, ‘always-ready’ to flee. An old woman recalled how she immediately prepared a bag of clothes when she heard about the border conflict in the summer of 2025. In February 2026, when the US attacked Iran, she again prepared for the worst. Vietnamese communities throughout Cambodia were hit by the rising costs of fuel, which made fishing trips increasingly expensive and less profitable. Anticipating that life might become even tougher in the next months, she bought a clay cooking pot that would allow her to feed her family if gas became unavailable. She had learned to cook with fire in the refugee camps.",
    ]),
]


ITEMS += [
    ("mai-ca-go", "vi", "Mai", "Cá gỗ", [
        "Từ tháng 6 âm lịch, nước ở Biển Hồ bắt đầu dâng lên, đó là mùa cá bơi vào lùm đẻ trứng.",
        "Mo Ghiệp, Bưng Xờ Tút là xứ xở của rừng, với những lùm bụi, kênh rạch, ở đó không có sông lớn, là xứ của những người ngồi tum một thời.",
        "Họ vào rừng, mang theo 1 con cá mồi được đẽo từ gỗ Cà Chắc hoặc Cứt Mọt, một loại gỗ chìm được trong nước, nó được dùng làm mồi để nhử cá Bông.",
        "Họ chọn 1 cây rừng to với những nhánh cây chắc chắn dễ ngồi, rồi làm 1 cái tum phủ kín lá cây để bóng mình không bị hắt xuống nước.",
        "Cá gỗ được buộc vào 1 sợi dây, thả xuống nước làm mồi nhử. Họ ngồi trong tum với một cây xà di và chờ đợi.",
        "Khi cá Bông bơi vào đúng tầm ngắm. Người ngồi trên sẽ đâm mạnh xuống.",
        "> “Một người có khi đâm được 100 kí lô cá mỗi ngày. Xuồng đậu êm đó, đâm bỏ dô xuồng, đâm bỏ dô xuồng. Xà di 5 mũi, như bàn tay mình á, đâm 1 cái xộn, dính 2 con cũng có nữa, cá điệp, cá bông gì đó. Cách đây 9,10 năm trước còn rừng thì cũng có thấy ngồi tum, giờ không còn thấy nữa”",
        "Một số người thu hút cá bằng cách giả tiếng kêu của Bìm Bịp, Cuốc, Cò. Cá Bông đặc biệt khoái tiếng kêu của Cò. Cò kêu ở đâu là cá Bông xuất hiện ở đó. Nó lần theo Cò vì biết sẽ có nhiều cá nhỏ tới đó để ăn cứt Cò.",
        "Cá Bông nổi tiếng dữ dằn, nó được gọi là cọp nước. Cá Bông 10 kí được mô tả to cỡ bắp đùi người lớn.",
        "> “Tháng 5, tháng 6 nước lên là nó dô lùm, dô bèo, dô bưng, rồi nó cắn ổ, nó đẻ. Nó đẻ là đảm bảo. Nó giữ con còn hơn là cọp á, không có con cá nào lại gần mà rỉa trứng của nó được đâu”.",
        "> “Nó mê con nhất hạng, bị đâm tét mình mẩy rồi mà nó không bỏ, vẫn quày trở lại”.",
        "Nhiều người không muốn làm nghề này vì “sợ đâm trúng con cá đang dắt con, đâm trúng rồi nó bỏ nguyên bầy con”.",
        "Một người đàn ông nói với tôi: “Làm nghề đó có tội lắm, vì gạt người ta”.",
        "“Gạt ai?” tôi hỏi.",
        "“Gạt con cá á”.",
        "Ngày nay nghề ngồi tum không còn nữa, vì rừng đã kiệt, cá không nhiều như xưa. Đó cũng là một trong nhiều nghề bị cấm ở Biển Hồ cũng như trên hệ thống sông ngòi quanh Tonle Sap.",
    ]),
    ("mai-khan-chang", "vi", "Mai", "Khăn chàng", [
        "Người Miên gọi khăn này là Cà Ma, còn người Việt thì gọi là Khăn Chàng. Khăn có nhiều màu khác nhau, được đàn ông và đàn bà cột đầu che nắng theo những cách khác nhau. Đàn bà đẻ thì dùng để quấn quanh đầu, cổ và tai để tránh gió những tháng đầu, khi con lớn hơn, họ dùng khăn địu con trên ngực, cho con áp gần vú mẹ.",
        "Bà Năm Hải đã chỉ cho tôi công thức nấu cơm bằng cái khăn này. Bà được nghe lại từ bà cố nội, người đã chạy từ Việt Nam đến Campuchia trong nạn giặc Láng Cháy vào gần cuối thế kỉ 19.",
        "Khi tôi bày những bức tranh vẽ bên trên cho một người đàn ông. Anh kể năm 1975 anh đang nằm trong bụng mẹ khi bà đang trên đường đi Việt Nam trong đợt trục xuất người Việt khỏi Campuchia bởi Khmer Đỏ.",
        "Mẹ anh đã đổi 1 cái khăn chàng để xin đi nhờ 1 chiếc xe bò vì bụng bà đã to, đi lại rất vất vả. Vừa đến Việt Nam thì bà đẻ anh ngay dưới bụi tre. Mẹ tròn con vuông. Người dân quanh đó nói bà đúng là dô mánh.",
        "Mẹ đặt tên anh là Dô. Sau này khi có đứa con trai đầu tiên, anh đặt tên con là Mánh.",
    ]),
    ("mai-dinh-bua", "vi", "Mai", "Đinh búa", [
        "> “Như thời gian trước, kim chỉ, lưỡi lam bàn đêm mình đâu có mua, mấy bà già hông có cho mua đâu nghe, may đồ bàn đêm cũng cấm nữa, ít khi may lắm, mấy bà già bả kĩ lắm. Đá lửa cũng không cho xài ban đêm đâu, mình xài hộp quẹt mà bằng đá lửa bàn đêm cũng không cho mua. Bởi đá lửa dùng để dô miệng người chết, bởi dậy không nên mua xài bàn đêm là ở chỗ đó. Còn bây giờ chết người ta để dàng dô miệng luôn. Còn kim chỉ mà mình mua bàn đêm thì cũng như mình mua để may đồ tang á, cần thì mới đi mua thôi, còn may đồ mặc thì không nên đi mua, cắt tóc bàn đêm mấy bà già cũng không cho cắt nữa, chải đầu bàn đêm cũng không cho chải nữa, bàn đêm là không cho cầm kéo”",
        "Danh sách những thứ cần kiêng cử ở trên nếu kể thêm thì còn có xà bông cục, thứ dùng để trét bên trong quan tài; đinh, bù loong, ốc vít, rìu, rựa, những vật dụng để đóng quan tài. Ngày nay, những người đàn ông ở một số ngôi làng như Kampong Luong, Pursat vẫn giữ thói quen dừng lại các công việc liên quan tới cưa, cắt, đóng đinh, vặn bù loong, ốc vít khi mặt trời bắt đầu lặn.",
    ]),
    ("mai-non-la", "vi", "Mai", "Nón lá", [
        "Trong một chiều hè năm 2024, khi ngồi cùng nhau trong National Archive of Cambodia, Lu đã chỉ cho tôi những hình ảnh đen trắng rất đẹp về sông nước Mekong. Chúng được chụp vào khoảng những năm 1960. Trong một số bức ảnh, thấp thoáng những người đội nón lá. Lu hỏi tôi: “Bạn có nghĩ đó là người Việt Nam không?”",
        "Câu trả lời đến với tôi 2 năm sau đó.",
        "Bà Út không quên được khoảng thời gian kinh hoàng những năm đầu 70, khi bà và những đứa trẻ con cùng xóm háo hức chạy ra coi máy bay. Những chiếc máy bay chuồn chuồn nối dài cả dây hai ba chục chiếc, sàn sạt trên bầu trời. Chiếc cuối cùng đã nã một loạt đạn xuống, mở đầu cho những ngày trốn chui trốn nhủi trong rừng sau đó. Nhiều gia đình không dám nấu cơm ban ngày vì sợ khói sẽ làm dấu cho máy bay tìm ra nơi ẩn nấp.",
        "Trong thời kì Cộng Hoà Khmer của Lon Nol (1970-1975), Tonle Sap là ranh giới giữa Khu 5 và Khu 6. Khu 5 như cách gọi của người dân: phía mặt trời lặn là vùng của LonNol. Khu 6: phía mặt trời mọc là vùng của Cộng Sản. Kampong Thom là một trong những khu vực chịu ảnh hưởng nặng nề nhất bởi những trận đánh bom dữ dội của lực lượng không quân Mỹ trong chiến dịch ném bom rải thảm trên khắp lãnh thổ Campuchia nhằm đẩy lùi Khmer Đỏ và quân đội Bắc Việt. Khu 6 được người dân mô tả các hố bom đều như “cái khuôn bánh khọt”.",
        "Bà Út kể: “Máy bay cánh ngang bay vèo qua nó bỏ bom, sáng ngày ra cá chết đặc sông, trắng xoá luôn”.",
        "Trong kí ức của bà, nón lá và áo dài là những trang phục mà mẹ vẫn thường mặc vào những dịp quan trọng. Nón lá cũng được đàn ông dùng nhiều để đội khi đi giăng câu, chài lưới. Nón lá được làm từ lá Cà Dàng.",
        "> “Ông nội có cái khuôn xoay làm cái nón luôn. Hồi đó cô Tám, cô Chín, mấy bà dãi ở trong chùa á, bả may nón từ lá Cà Dàng, bả có cái khuôn, bả may bán. Cái khuôn xoay ra được, rồi bắt đầu để lá dô, kim xỏ. Miên trên lơ cao nó cũng đội, nó cũng làm, đội làm ruộng làm đồ. Cái lá thốt nốt nó làm tựa cái nón lá của mình. Miên ngày xưa nó cũng khéo tay lắm, lấy cái kiểu nó làm. Sau này đội cái nón đó nó nói mình là người Diệt Cộng, nó oánh đứt đường dây, không còn cái lương thực.”",
        "Không ai dám đội nón lá khoảng thời gian đó. “Đội nón lá nó nói mình Diệt Cộng, nó bỏ bom chết luôn”.",
        "Những chiếc nón được thay bằng khăn chàng (mà người Miên gọi là Cà Ma) để bịt đầu. Trong nỗi sợ hãi, những chỉ dấu căn tính Việt đã ẩn đi để giấu mình lặng lẽ.",
    ]),
    ("mai-nap-xoong", "vi", "Mai", "Nắp xoong", [
        "Một buổi chiều hè năm 2018, ven một cái hồ lớn tại Tây Ninh, Việt Nam, lúc đó tôi đang ngồi ngáo ngơ trên một cái nhà sàn cao lênh khênh (có lẽ là khoảng hơn 3m) của Út Lan, những cái cột chống đỡ bên dưới sàn trông khá nhỏ khiến một đứa sợ độ cao như tôi không thấy vững tâm một chút nào.",
        "Những năm 2017, 2018, khu vực này là điểm đến lí tưởng của nhiều gia đình quyết định rời bỏ Biển Hồ ở Campuchia, vượt biên đi Việt Nam. Sắc lệnh kiểm tra và thu hồi các giấy tờ bị coi là không hợp lệ diễn ra vào năm 2017 đã khiến tình trạng của những người gốc Việt không quốc tịch nơi đây càng trở nên bấp bênh. Nhiều người quyết định dời sang Việt Nam, nơi họ hy vọng được cấp giấy tờ để có một cuộc sống mới ổn định. Họ truyền tai nhau về một cái hồ lớn ở Tây Ninh nơi có khả năng duy trì nghề cá và có nhiều đoàn từ thiện hay lui tới cứu trợ. Rất nhiều gia đình đã kéo tới. Những cái chòi cao lênh khênh phủ cao su đen được dựng lên ép sát cạnh nhau bên bờ lộ. Dù vậy vẫn bị ngập vào mùa nước lên.",
        "Một cơn giông ập đến khi Út Lan đang sắp nấu xong bữa tối.",
        "Trời đen kịt.",
        "Gió giật và sấm chớp đùng đùng.",
        "Cả cái nhà sàn rung lên bần bật làm tôi sợ xanh mặt, cảm giác như nó sắp lật xuống đến nơi.",
        "Đột nhiên một tràng âm thanh của kim loại va vào nhau chói tai rộ lên từ các nhà xung quanh. Tôi còn chưa nhận ra điều gì thì Út Lan đã lao tới cầm cái vá inox và gõ cật lực vào cái mâm nhôm treo gần đó.",
        "Ở gian nhà sàn sát cạnh bên, bà Năm, chị dâu của Út Lan cũng đang cầm 2 cái nắp vung đập vào nhau. Tiếng xèng xèng kêu vang cả xóm, hoà cùng tiếng phần phật của những tấm bạt đang căng mình trong gió. Chỉ một chốc lát sau, trời yên dần. Út Lan vẫn còn gõ mâm. Bà Năm thò đầu sang kêu: “Được rồi bà nội ơi, gõ nữa lủng cái mâm bây giờ”. Rồi 2 bà phá lên cười.",
        "Lúc sau, khi tôi hỏi thì Út Lan nói gõ vậy để làm ồn, cho ông Cù sợ, ổng đi chỗ khác.",
        "“Ông Cù nào?” tôi ngơ ngác.",
        "“Ông Cù là…ông Cù á. Cô hổng biết hả? Ổng bay dòng dòng trên trời”.",
        "Sau này, trong câu chuyện với những người khác tôi mới biết ông Cù là cá sấu, khi tu luyện thành rồi, ổng bay lên trời. Trong khi đi, ổng giãy, mới thành giông gió như vầy.",
        "Ở Biển Hồ, người ta còn gõ xèng xèng mỗi khi nhìn thấy “Thực ăn trăng”. Họ gõ để trăng được nhả ra. “Ăn no ói ra thì cũng được, dân tình sống được”.",
        "“Lòi ngang hông là đầy đủ, là để trong bụng nó đó. Là cái năm đó dân tình no đủ.”",
        "“Còn ỉa ra sau là đói đó nghen”.",
    ]),
    ("mai-cay-mahat", "vi", "Mai", "Cây Ma Hát", [
        "Từng có một xứ sở tên là Ma Hát, nơi hồn ma của các thai phụ còn lảng vảng và hát ru con. Những người làm nghề giăng lưới, giăng câu đến ngày nay còn lưu truyền nhiều câu chuyện đáng sợ về vùng đất này.",
        "Ma Hát trong quá khứ xa xưa có nhiều cây rừng khổng lồ hai, ba người ôm. Mùa nước lên, xác người chết được đóng vào hàng và gác lên cây, chờ đến khi nước giựt, bày bờ thì hạ xuống chôn hoặc đốt.",
        "> “Người ta bỏ dô hàng rồi, cũng có số người ta quấn bằng tre. Miên nó bó bằng tre thì nhiều. Miên dẫu nó cũng có hàng, nhưng cái đít nó không có kín, bằng tre, bởi dậy con này con kia nó cũng chui qua, bàn đêm tui chạy giỏ tui pha đèn rồi nó bưng qua cái quần cái áo gì ở trong ra, bởi dì hàng Miên ta kêu là hàng hông đáy, chỉ là ở dưới nó đóng dẻ thưa thưa dậy thôi, chơ nó hông có đáy như hàng Diệc Nam, rồi con này con kia nó bươn ra”.",
        "> “Nó cũng để nằm ngang y chang dưới đất dậy á. Cái hàng nó nằm thòng ra nhánh cây, bắt đầu tôn ra 2 đầu, nó cột néo cột đầu dữ lắm cho chắc chắn đã, cái nhánh cây ra nó bự lớn lớn. Treo lên cái nhánh cây không cho nó ngập, chừng nào tới mùa hạn, khô đất đàng goàng, người ta mới thòng cái hàng này xuống, người ta mới đem đi chôn ở đó. Có người đem chôn chỗ đó đi, có người đem chỗ khác chôn. Mà đa số là chôn chỗ đó, chứ thời đó còn nghèo khổ. Những năm 78, 79 người Diệc Kiều lên đây còn nghèo khổ, không có cái máy mà chạy, có đem đi đâu được”.",
        "> “Đi thì được, bom bỏ chết luôn. Chào mà gác này là chào bom đạn, chào năm 70 đó. Chào đó cha mẹ chết á ha, nội trong nhà dợ chồng con cái thôi, không có ai lại đâu, đi chịu, đi chôn, đi gác ên mình thôi á. Ông nội chết hồi năm 70 á heng, bác Ba là ở bên Mạc La, là ông nội thở hơi cá rồi mà ổng mở con mắt goài, không có dứt hơi, rồi ba mới bắt buộc, đi 3 người 3 dầm, bơi từ đây đi tới Mạc La, bơi bàn đêm đó heng, bơi rước bác Ba, chỉ có 1 người thôi, chớ dợ cũng chưa được đi nữa. Đó, bơi qua đặng cho bác Ba ổng dô ổng dái lạy, chơ hông có ai đâu, xóm làng hông có ai lại đâu. Bơi bàn đêm tới sáng, rồi chờ đêm xuống mới lại bơi dìa, chơ hông có dám bơi bàn ngày. Đó, rồi đem đi đâu chôn? Hông có đem đi đâu chôn đâu”.",
    ]),
    ("mai-vuon-mini", "vi", "Mai", "Vườn mini", [
        "> “Hồi đó bà ngoại bả già rồi, con nít nằm mà đau kiểu xưa nó hông có nhà thuốc tây mình bao nhiêu đâu, bả hái lá này lá kia lá nọ bả ngâm nấu cho uống dậy mà nó hết bệnh. Mình còn trẻ mình ở dới bà ngoại đó mình nhớ cái cây đó, thuốc đó, rồi bây giờ mình nhớ dài chục thứ dậy. Con nít hồi đó đâu đem lại cái mắt trắng nhợt, cái bụng bính rịnh dầy nè, bà ngoại cho uống chừng 2,3 nồi là xổ, cái bụng xép lại là ăn cơm, đút cơm cho ăn hổng kịp. Bà ngoại bả có cái tài hốt thuốc. Bả mới có ngoài 45 tuổi. Con nít đau ban, đau này kia không có tiền đi nhà thương thì đem lại bả. Mà hồi đó khó kiếm nhà thương lắm. Rồi lớn lên, má của cô làm mụ dường. Hồi đó mụ dường này nè, tui nói dới cô đó heng, mà những người có thai có khi đái ra máu mà hông có một chai nước biển mà dô nữa. Rồi không biết thuốc gì đâu. Bà mẹ hồi đó bà nấu thuốc nam cho uống, mà hết đó. Bởi dậy cái gánh bên ngoại mình dới má mình đó bả rành cái dụ thuốc nam này dữ lắm. Không có ai dạy đâu. Tự hiểu cái thuốc đó rồi làm ra dậy đó, đó đó truyền ra dậy đó. Thì ông bà mình trước cũng ở Diệt Nam không a, lên đây rồi cũng nhớ sự tích như dầy như dầy rồi làm theo theo dầy, rồi chuyền nối con cháu theo. Chơ bà ngoại sống tới 100 tuổi mới chết đó”",
        "Người Việt chữa bệnh chủ yếu bằng thuốc nam. Đàn bà sanh đẻ uống nước cây Cà Dăm, Cỏ Cú, Kiến Diều. Mắc Cỡ Gai chữa tiểu mặn, nhức mỏi, sưng mình. Húng Quế thì giảm mỡ v.v. Họ thường trồng quanh nhà một số loại cây tốt cho sức khoẻ như sả, gừng, húng quế, nghệ đen, lưỡi hổ,…",
    ]),
    ("mai-muoi", "vi", "Mai", "Muối", [
        "Những ngày chúng tôi còn nhỏ, mỗi khi tan làm về trễ, mẹ thường cuống quýt nấu cho chúng tôi ăn vội để còn kịp đến trường.",
        "Trứng chiên của mẹ đơn giản, chỉ gồm trứng và muối hột, không cầu kì như những món trứng chiên khác mà sau này lớn lên tôi được ăn, có hành, cà chua, nấm, thịt, hoặc nhiều thứ khác nữa.",
        "Món trứng của mẹ làm tôi thi thoảng giật mình, nhăn mặt khi nhai cái đốp trúng nguyên một hột muối to. Cái vị mặn chát đó làm tôi bực mình.",
        "Tôi đã không biết rằng, phải đến rất nhiều năm sau này, tôi mới biết đến một vị mặn rất khác của lịch sử.",
        "Núi Chín Nốt, Núi Con Rây, Núi Kép, Núi Đa, Đập thằng Pốt ở tỉnh Kampong Thom là những cái tên khắc sâu trong kí ức nhiều người dân, nơi họ đã bị dời đến vào năm 1975, thời kì Khmer Đỏ. Họ đã phải sống trong các trại tập trung, ăn uống thiếu thốn và lao động đến kiệt sức. Nhiều người chết vì bị hành hình hoặc đói và bệnh tật. Muối vô cùng khan hiếm. Cơ thể người sưng lên như những cái bao, phụ nữ bị mất kinh nguyệt.",
        "> “Quá đói rồi. 4 tháng mấy mà không có muối mà ăn. Muối có 1 muỗng mà ăn hết 3 gia đình trong cái nhà vầy. Chia nhau cục cục. Cục chỉ được ba lớn dầy nè. Cô 1 cục, tui 1 cục, thằng này 1 cục, cục tròn tròn hết vầy. Còn dư 1 cục phải không? Nhà cô con đông, cho cô. Còn tui được 1 cục, thằng này 1 cục, cục cục đều vầy, rồi. Dề tới Diệc Nam mặt mày xanh lè xanh lét. Kẻ dề dưới cạo đầu. Đâu có xà bông tắm rửa gì đâu, đâu có nước nôi gì đâu cô. Cái vũng trâu đằm bao lớn dậy nè, lấy cái chén múc nước. Múc nước đổ dô đó, múc nước đổ dô đó. Không có nước uống đâu. Chờ lắng đất lại, lấy cái nước trong đó mà uống. Khổ dậy đó. Cụm 200 gia đình, nó đưa cho chục kí lô gạo, ăn sao đủ. Nấu cái chảo dậy nè, mình ăn có đủ đâu, lỏng chỏng trong mình dậy đó. Mới đi bẻ thêm thả dô nấu, nấu ăn sống qua ngày mới dề được Diệc Nam. Chớ ở đó biết ngày nào chết, ngày nào sống đâu. Ngủ 1 đêm sáng dậy thì biết: ờ mình sống rồi, sống thêm được ngày nay, không biết ngày mai thế nào nữa. Dậy đó”.",
        "Theo lời kể truyền tai nhau từ các nạn nhân còn sống, chính phủ Việt Nam đã chở rất nhiều muối sang để đổi lấy mạng sống cho những người còn lại. Toàn thể số người Việt này đã bị trục xuất ra khỏi lãnh thổ Campuchia vào năm 1975. Cho đến đầu những năm 80, khi đội quân Khmer đỏ đã tạm bị dẹp yên, nhiều người đã quành trở lại Campuchia và sống ở đó cho đến ngày nay.",
    ]),
    ("mai-mo-neo", "vi", "Mai", "Mỏ neo", [
        "**Lui dô – lui ra**",
        "Khi nước Biển Hồ dâng lên, những ngôi nhà nổi bắt đầu nhổ tỳ lui dô từ từ. Họ tiến về phía bờ theo nhịp dâng của nước. Những ghe và nhà nhỏ thường lui trước, các ngôi nhà lớn, cửa tiệm theo sau. Như thể là một cuộc đua, không ai muốn bị kẹt lại phía sau, càng xa bờ, sóng càng lớn, nguy cơ rã bè, hư nhà càng cao. Người ta lui bằng tay hoặc xuồng máy, tuỳ theo độ sâu của nước và độ lớn của ngôi nhà. Tới mực nước cạn, không thể lui nữa, họ thả neo xuống, chờ nước lên thì nhổ neo và lui tiếp. Băng qua những đồng cỏ, những lùm bụi Mai Dương, những cây rừng lớn, nhỏ, cuối cùng, họ cũng tới chỗ của mình. Khoảng thời gian lui dô này thường mất 2 đến 3 tháng, tuỳ theo nhịp chảy của nước từ Mekong tràn về.",
        "“Đợt này lui dô tới chỗ rồi chị ơi”. Mỗi khi nghe câu nói đó trên điện thoại, tôi cảm nhận được một sự hân hoan dễ chịu. Nó đánh dấu một khoảng nghỉ về địa lí, thời gian và nhịp sinh hoạt, khi các ngôi nhà không phải chen chúc, xô đẩy nhau giữa các lùm bụi, mà đậu tiếp nối thành hàng, tạo ra các lối đi cho thuyền ghe, như một thị trấn nhỏ dập dềnh trên mặt nước.",
        "Ngày đầu tiên tới thăm ngôi làng, khi mọi người đang ngồi ăn cơm cùng nhau, bỗng một tiếng máy nổ vang lên gần đó. Đột nhiên tất cả mọi người đồng loạt thả đũa, bỏ chạy tứ tán. Trong một tích tắc, chỉ còn tôi ngồi ngơ ngác, tay vẫn bưng dĩa cơm, không hiểu chuyện gì đang xảy ra. Đó là khi một ngôi nhà phía trước bắt đầu nổ máy lui nhà. Các ngôi nhà theo sau ngay lập tức phải tham gia cùng, để không gây tắc ngẽn hoặc bị kẹt lại. Người lái giỏ mủ, người nhổ neo, người nhảy sông đạp lùm, người cột dây kéo xuồng, người canh bên hông nhà để không xô bể vách nhà bên cạnh, mùi khói, mùi cỏ thúi, tiếng la, tiếng gọi, náo động một vùng.",
        "Tháng 9, tháng 10, nước bắt đầu giựt lại, tới chừng nước cạn, các nhà lớn, cửa tiệm bắt đầu lui ra, tiếp theo sau là các ghe và nhà nhỏ. Lui ra thì không kẹt lùm, nhưng sóng gió, phải bỏ neo cho siết kẻo gió tới trôi nhà. Họ lui dần ra xa, qua khỏi miễu ông Tà, ăn xong cái tết âm lịch thì lui tiếp, đến khi tới cái tỳ của mình. “Xứ Biển Hồ lui nhà như ăn cơm bữa.”",
    ]),
    ("mai-ruot-ngua", "vi", "Mai", "Ruột ngựa", [
        "> “Hồi đó thằng này đẻ khu 2, đẻ chung với thằng thứ 3 đó đó. Được có mình thằng đó thôi mà gạo nó cho mình một miếng để dành nấu cháo đặc đặc cho con nó ăn đặng mà sống, còn mẹ thì ăn cám dới đọt mì, đọt lang mà sống. Kể tới thời gian đó rồi nhớ tới rồi chảy nước mắt. Tính chết thôi chớ không có tính sống đâu con, chết rồi, chết hết rồi hông còn, thành ra rồi bây giờ nhắc lại cho con sau này phải ráng nhớ. Rồi cơm khô đó heng, để dành đây không phải là để trong thùng đâu. Lát nữa con may cái ruột ngựa, con dồn dô con mới để trong này chút chút, trong kia chút chút, nó có dô nó quánh rồi, nó giựt đồ ăn của mình, nó đi rồi mình còn mấy cái đó mình moi xuống cho con cho cháu mình ăn rồi mà sống. Chào này chưa biết đâu con ơi.”",
        "Nỗi ám ảnh về những giai đoạn bạo loạn, di dời, đói khát ngập tràn trong lời kể của bà Sáu. Năm 1975, gia đình bà đi Việt Nam với dải ruột ngựa đeo trên người mỗi thành viên, bên trong chứa cơm khô. Họ không dám ăn nhiều, khi nào đói quá thì moi ra chút chút nhai và uống nước, cầm cự cho tới Việt nam. Trải nghiệm về những trận đói và sự bấp bênh của đời sống đã khiến bà luôn tích trữ cơm khô trong nhà để phòng ngừa. Vảy nước muối vào cơm, phơi khô, không sợ hư hại gì. Bằng cách này bà đã tích trữ được hai chục kí lô cơm khô cất sau nhà khi tôi gặp bà.",
    ]),
]


def write(item):
    id, lang, author, title, paras = item
    body = "\n\n".join(" ".join(p.split()) for p in paras)
    md = (
        "---\n"
        f"id: {id}\n"
        f"title: {title}\n"
        f"author: {author}\n"
        f"lang: {lang}\n"
        "---\n\n"
        f"{body}\n"
    )
    path = os.path.join(OUT, f"{id}.{lang}.md")
    with open(path, "w", encoding="utf8") as fh:
        fh.write(md)
    return path, len(body)


def main():
    from translations import TRANS

    os.makedirs(OUT, exist_ok=True)
    total = 0
    for item in ITEMS:
        path, n = write(item)
        total += n
        print(f"{n:6d}  {os.path.relpath(path, ROOT)}")

    authors = {item[0]: item[2] for item in ITEMS}
    trans_total = 0
    for id_, langs in TRANS.items():
        if id_ not in authors:
            raise SystemExit(f"translation for unknown id: {id_}")
        for lang, (title, paras) in langs.items():
            path, n = write((id_, lang, authors[id_], title, paras))
            trans_total += n
            print(f"{n:6d}  {os.path.relpath(path, ROOT)}  (translation)")

    print(f"\n{len(ITEMS)} originals + {sum(len(v) for v in TRANS.values())} translations")
    print(f"{total} chars original, {trans_total} chars translated")


if __name__ == "__main__":
    main()
