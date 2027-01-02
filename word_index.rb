# A word points to each matching lyric line, in printed page order.
class WordIndex < HSPage
  STOP_WORDS = %w[
    a about above after again against all am an and any are art as at
    be been before being below between both but by can cannot can’t could
    did do does don’t dost doth each every for from had has hast hath have
    he her here hers herself him himself his how i if in into is it its itself
    i’d i’ll i’m i’ve let may me might mine more most must my myself
    no nor not now o of off oh on or other our ours ourselves out over o’er
    shall shalt she should so some such than that the thee their them themselves
    then there there’s these they thine this those thou through thro thy thyself
    till tis to too twas under until unto up us was we we’ll we’re were what
    when where which while who whom whose why will wilt with would ye you your yours
  ].freeze
  TOKEN = /[[:alpha:]]+(?:[’'][[:alpha:]]+)*/

  def self.generate
    entries = Hash.new { |hash, word| hash[word] = [] }
    files = Dir[sf('lyrics/*.txt')].sort_by do |path|
      page = File.basename(path, '.txt')
      [page.to_i, page]
    end
    files.each do |path|
      page = File.basename(path, '.txt')
      heading, *lines = File.readlines(path, encoding: 'UTF-8', chomp: true)
      title = heading.sub(/^# /, '')
      lines.each do |line|
        next if line.strip.empty? || line.strip == '[chorus]'

        words = line.scan(TOKEN).map { |token| normalize(token) }
        words.group_by(&:itself).each do |word, matches|
          entries[word] << [page, title, line.strip, matches.length]
        end
      end
    end
    groups = entries.keys.sort.group_by { |word| word[0] }
    new(entries, groups).gen
    groups.each_key { |letter| new(entries, groups, letter).gen }
  end

  def self.normalize(token)
    token.downcase.tr("'", "’")
  end

  def initialize(entries, groups, letter = nil)
    @entries, @groups, @letter = entries, groups, letter
    @filename = letter ? "word_index_#{letter}.html" : 'word_index.html'
    @title = letter ? "Word Index · #{letter.upcase}" : 'Word Index'
    @subtitle = 'A concordance of the lyrics'
  end

  def gen_body
    gen_template('words.erb')
  end

  def common(word)
    STOP_WORDS.include?(word) ? ' class="common"' : ''
  end

  def highlight(line, word)
    line.split(/(#{TOKEN})/o).map do |part|
      token = CGI.escapeHTML(part)
      WordIndex.normalize(part) == word ? "<mark>#{token}</mark>" : token
    end.join
  end
end
