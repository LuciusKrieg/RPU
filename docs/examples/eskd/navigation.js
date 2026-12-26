var doc = new PDFDocument(scriptArgs[0])
var index = JSON.parse(read(scriptArgs[1]))
var pages = index.pages
var root = doc.getTrailer().Root
var outline = doc.addObject(doc.newDictionary())
outline.put("Type",doc.newName("Outlines"))
root.put("Outlines",outline)
root.put("PageMode",doc.newName("UseOutlines"))
var last = null
for (var i=0;i<pages.length;i++){
    var item = doc.addObject(doc.newDictionary())
    item.put("Title",doc.newString(pages[i][1]))
    item.put("Parent",outline)
    var dest = doc.newArray()
    dest.push(doc.findPage(pages[i][0]-1))
    dest.push(doc.newName("Fit"))
    item.put("Dest",dest)
    if(i===0)outline.put("First",item)
    else { last.put("Next",item);item.put("Prev",last) }
    last=item
}
outline.put("Count",pages.length)
outline.put("Last",last)
var mm = 72 / 25.4
function addLink(from, to, box) {
    var page = doc.findPage(from-1)
    if (!page.Annots) page.put("Annots",doc.newArray())
    var link = doc.newDictionary()
    link.put("Type",doc.newName("Annot"))
    link.put("Subtype",doc.newName("Link"))
    var rect = doc.newArray()
    for (var k=0;k<4;k++) rect.push(box[k]*mm)
    link.put("Rect",rect)
    var border = doc.newArray()
    for (var k=0;k<3;k++) border.push(0)
    link.put("Border",border)
    var dest = doc.newArray()
    dest.push(doc.findPage(to-1))
    dest.push(doc.newName("Fit"))
    link.put("Dest",dest)
    page.Annots.push(doc.addObject(link))
}
for(var j=0;j<index.links.length;j++) {
    var link = index.links[j]
    addLink(link[0],link[1],link[2])
}
doc.save(scriptArgs[2],"compress,garbage=deduplicate")
